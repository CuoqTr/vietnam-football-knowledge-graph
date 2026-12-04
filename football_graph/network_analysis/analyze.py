"""Analyze only the two explicitly supplied CSVs; preserve source files."""
from pathlib import Path
import sys, csv, json, hashlib, collections, math
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / 'analysis_vendor'))
import networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RELATIONS = {
    'Chịu sự chỉ đạo của HLV': 'COACHED_BY', 'Thi đấu tại CLB': 'PLAYED_FOR',
    'Triệu tập đội tuyển quốc gia': 'CALLED_UP', 'Đồng đội tại CLB': 'TEAMMATE',
    'Trọng dụng đội tuyển quốc gia': 'FAVORED_NATIONAL', 'Chuyển nhượng giữa các CLB': 'TRANSFERRED_TO',
    'Cho mượn giữa các CLB': 'LOANED_TO', 'Đào tạo trẻ tại CLB': 'YOUTH_TRAINED_AT',
    'Đôn lên đội 1': 'PROMOTED', 'Huấn luyện tại CLB': 'COACHED_CLUB',
    'Huấn luyện đội tuyển quốc gia': 'COACHED_NATIONAL', 'Trợ lý huấn luyện tại CLB': 'ASSISTANT_CLUB',
    'Trợ lý huấn luyện đội tuyển quốc gia': 'ASSISTANT_NATIONAL', 'Trọng dụng tại CLB': 'FAVORED_CLUB',
}
LABELS = {'Cầu thủ':'Player', 'Huấn luyện viên':'Coach', 'Cầu thủ & Huấn luyện viên':'PlayerCoach',
          'Câu lạc bộ':'Club', 'Đội tuyển quốc gia':'NationalTeam'}

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))

def write_csv(name, rows):
    rows = list(rows)
    if not rows: return
    with (BASE/name).open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main():
    nodes=read(BASE.parent/'vn_football_nodes.csv'); edges=read(BASE.parent/'vn_football_edges.csv')
    assert len({n['ID'] for n in nodes})==len(nodes), 'Duplicate node IDs'
    assert len({e['ID'] for e in edges})==len(edges), 'Duplicate edge IDs'
    ids={n['ID'] for n in nodes}
    assert all(e['node 1'] in ids and e['node 2'] in ids for e in edges), 'Missing endpoints'
    assert all(e['relationship'] in RELATIONS for e in edges)
    G=nx.MultiDiGraph()
    for n in nodes: G.add_node(n['ID'], name=n['Họ và tên'], type=n['Loại nút'], wikipedia=n['Link Wikipedia'])
    for e in edges: G.add_edge(e['node 1'],e['node 2'],key=e['ID'],id=e['ID'],relation=e['relationship'])
    D=nx.DiGraph(G); U=nx.Graph(D); U.remove_edges_from(nx.selfloop_edges(U))
    D.remove_edges_from(nx.selfloop_edges(D))
    components=sorted(nx.connected_components(U), key=lambda c:(-len(c),min(c)))
    component={n:i for i,c in enumerate(components) for n in c}
    communities=sorted(nx.community.louvain_communities(U,weight=None,seed=42,resolution=1),key=lambda c:(-len(c),min(c)))
    community={n:i for i,c in enumerate(communities) for n in c}
    print('Computing exact centralities and shortest paths...',flush=True)
    pr=nx.pagerank(D,alpha=.85,weight=None,tol=1e-12,max_iter=1000)
    bet=nx.betweenness_centrality(U,normalized=True,weight=None)
    close=nx.closeness_centrality(U); core=nx.core_number(U)
    pos=nx.spring_layout(U.subgraph(components[0]),seed=42,iterations=180,weight=None)
    isolates=list(nx.isolates(U))
    for i,n in enumerate(isolates): pos[n]=(-1+2*i/max(1,len(isolates)-1),-1.22)
    metrics=[]
    for n in G:
        row={'id':n,**G.nodes[n],'degree':U.degree(n),'degree_centrality':U.degree(n)/(len(U)-1),
             'in_degree':D.in_degree(n),'out_degree':D.out_degree(n),'raw_in_degree':G.in_degree(n),'raw_out_degree':G.out_degree(n),
             'pagerank':pr[n],'betweenness':bet[n],'closeness':close[n],'kcore':core[n],
             'component':component[n],'community':community[n]}
        metrics.append(row)
        nx.set_node_attributes(G,{n:{k:v for k,v in row.items() if k!='id'}})
    metrics.sort(key=lambda r:(-r['pagerank'],r['id']))
    write_csv('node_metrics.csv',metrics)
    for metric in ['pagerank','betweenness','degree','kcore']:
        write_csv('top_'+metric+'.csv',sorted(metrics,key=lambda r:(-r[metric],r['id']))[:20])
    triples=collections.Counter((e['node 1'],e['node 2'],e['relationship']) for e in edges)
    write_csv('duplicate_triples.csv',({'source':a,'target':b,'relationship':r,'count':c} for (a,b,r),c in triples.items() if c>1))
    largest=U.subgraph(components[0])
    comm_rows=[]
    for i,c in enumerate(communities):
        leaders=sorted(c,key=lambda n:-pr[n])[:5]
        comm_rows.append({'community':i,'nodes':len(c),'internal_edges':U.subgraph(c).number_of_edges(),
                          'leaders':'; '.join(G.nodes[n]['name'] for n in leaders)})
    write_csv('communities.csv',comm_rows)
    stats={'source_files':{p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [BASE.parent/'vn_football_nodes.csv',BASE.parent/'vn_football_edges.csv']},
           'nodes':len(G),'raw_edges':G.number_of_edges(),'node_types':dict(collections.Counter(n['Loại nút'] for n in nodes)),
           'relationship_types':dict(collections.Counter(e['relationship'] for e in edges)),
           'duplicate_node_ids':0,'duplicate_edge_ids':0,'missing_endpoints':0,
           'self_loops':nx.number_of_selfloops(G),'duplicate_triples_extra_rows':sum(c-1 for c in triples.values()),
           'directed_unique_pairs':D.number_of_edges(),'undirected_unique_pairs':U.number_of_edges(),
           'density_directed':nx.density(D),'density_undirected':nx.density(U),'mean_unique_degree':sum(dict(U.degree()).values())/len(U),
           'weak_components':len(components),'component_sizes':[len(c) for c in components],
           'strong_components':nx.number_strongly_connected_components(D),'isolates':list(nx.isolates(U)),
           'average_clustering':nx.average_clustering(U),'transitivity':nx.transitivity(U),
           'largest_component_nodes':len(largest),'largest_component_diameter':nx.diameter(largest),
           'largest_component_average_shortest_path':nx.average_shortest_path_length(largest),
           'louvain_communities':len(communities),'non_singleton_communities':sum(len(c)>1 for c in communities),'community_sizes':[len(c) for c in communities],
           'modularity':nx.community.modularity(U,communities,weight=None),'max_kcore':max(core.values()),
           'algorithm_engine':'NetworkX '+nx.__version__,'seed':42,'pagerank_alpha':.85,
           'projection':'PageRank: directed unique pairs; other metrics: undirected unique pairs without loops; all unweighted'}
    (BASE/'stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    nx.write_graphml(G,BASE/'network.graphml')
    data={'nodes':[{**r,'x':round(float(pos[r['id']][0]),5),'y':round(float(pos[r['id']][1]),5)} for r in metrics],
          'edges':[{'id':e['ID'],'source':e['node 1'],'target':e['node 2'],'relation':e['relationship']} for e in edges], 'stats':stats}
    (BASE/'graph_data.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    template=(BASE/'viewer_template.html').read_text(encoding='utf-8')
    (BASE/'network.html').write_text(template.replace('__GRAPH_DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    fig,ax=plt.subplots(figsize=(16,12),facecolor='#f5f7fb'); ax.set_facecolor('#f5f7fb')
    nx.draw_networkx_edges(U,pos,ax=ax,alpha=.075,width=.35,edge_color='#34445c')
    palette=['#2079b0','#db8c24','#7a60b0','#269b7d','#cf587a','#a3a025','#389aa8']
    nx.draw_networkx_nodes(U,pos,ax=ax,node_size=[10+6500*pr[n] for n in U],node_color=[palette[community[n]%7] if U.degree(n) else '#a8afb8' for n in U],linewidths=.3,edgecolors='white')
    top=sorted(U,key=lambda n:-bet[n])[:12]
    for side in [-1,1]:
        group=sorted([n for n in top if (pos[n][0]<0)==(side<0)],key=lambda n:pos[n][1])
        for i,n in enumerate(group):
            y=-.8+1.6*i/max(1,len(group)-1)
            ax.annotate(G.nodes[n]['name'],xy=pos[n],xytext=(side*1.1,y),ha='right' if side<0 else 'left',va='center',fontsize=9,arrowprops={'arrowstyle':'-','color':'#8c98a8','lw':.65},bbox={'facecolor':'#f5f7fb','edgecolor':'none','alpha':.9})
    ax.text(0,-1.32,f'{len(isolates)} nút cô lập',ha='center',fontsize=10,color='#566277')
    ax.set_title(f'MẠNG BÓNG ĐÁ VIỆT NAM — {len(G):,} NÚT / {len(edges):,} QUAN HỆ\nMàu: 7 cộng đồng có nhiều nút · Kích thước: PageRank · Nhãn: 12 nút có độ trung gian cao nhất',fontsize=16,pad=20)
    ax.set_xlim(-1.9,1.9);ax.set_ylim(-1.4,1.15)
    ax.axis('off'); fig.tight_layout(); fig.savefig(BASE/'network.png',dpi=170); plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(16,7))
    for ax,metric,title in zip(axes,['pagerank','betweenness'],['PageRank (có hướng)','Độ trung gian (vô hướng)']):
        rows=sorted(metrics,key=lambda r:-r[metric])[:12][::-1]
        ax.barh([r['name'] for r in rows],[r[metric] for r in rows],color='#237a92');ax.set_title(title);ax.spines[['top','right']].set_visible(False)
    fig.tight_layout();fig.savefig(BASE/'rankings.png',dpi=170);plt.close(fig)
    lines=['# Phân tích mạng bóng đá Việt Nam','','## Phạm vi và phương pháp',
           'Chỉ phân tích `football_graph/vn_football_nodes.csv` và `football_graph/vn_football_edges.csv`. Không trộn các bản release/topic/assignment.',
           'Giữ nguyên toàn bộ ID, chiều và loại quan hệ trong đồ thị đa cạnh gốc. Các cạnh khác ID vẫn được nhập kể cả trùng bộ ba.',
           'PageRank dùng cặp nút có hướng duy nhất, không trọng số, alpha=0,85. Các chỉ số cấu trúc, betweenness chính xác, closeness, k-core và Louvain dùng cặp nút vô hướng duy nhất, bỏ tự nối, không trọng số. Louvain resolution=1, seed=42. Closeness có hiệu chỉnh thành phần rời rạc của NetworkX.',
           'Bậc unique là số hàng xóm khác nhau; raw_in/out_degree là số quan hệ CSV. Không dùng số dòng lặp làm trọng số. Hướng theo CSV có thể không biểu diễn luồng ảnh hưởng; PageRank ở đây chỉ là chỉ số cấu trúc.',
           '', '## Thống kê', '', '| Chỉ số | Giá trị |','|---|---|']
    for key in ['nodes','raw_edges','directed_unique_pairs','undirected_unique_pairs','duplicate_triples_extra_rows','self_loops','mean_unique_degree','density_directed','density_undirected','weak_components','strong_components','average_clustering','transitivity','largest_component_diameter','largest_component_average_shortest_path','louvain_communities','modularity','max_kcore']:
        v=stats[key]; lines.append(f'| {key} | {v:.6f} |' if isinstance(v,float) else f'| {key} | {v} |')
    lines+=['',f'Thành phần lớn nhất có {len(largest)} nút; {len(isolates)} nút cô lập. Louvain tìm được {sum(len(c)>1 for c in communities)} cộng đồng có nhiều nút và {len(isolates)} cộng đồng đơn lẻ.', '', '## Loại nút','','| Loại | Số lượng |','|---|---|']
    lines += [f'| {k} | {v} |' for k,v in stats['node_types'].items()]
    lines+=['','## Loại quan hệ','','| Loại | Số lượng |','|---|---|']
    lines += [f'| {k} | {v} |' for k,v in stats['relationship_types'].items()]
    for metric,title in [('pagerank','PageRank'),('betweenness','Độ trung gian'),('degree','Số hàng xóm')]:
        lines+=['',f'## Top 10 — {title}','','| ID | Tên | Loại | Điểm |','|---|---|---|---|']
        for r in sorted(metrics,key=lambda r:(-r[metric],r['id']))[:10]: lines.append(f"| {r['id']} | {r['name']} | {r['type']} | {r[metric]:.6f} |")
    lines+=['','## Diễn giải và giới hạn',
            'Nút có độ trung gian cao nằm trên nhiều đường đi ngắn nhất, phù hợp để khảo sát vai trò nối các nhóm. PageRank cao phản ánh cấu trúc liên kết có hướng của bộ CSV, không chứng minh tài năng, quyền lực hay chất lượng chuyên môn.',
            'Cộng đồng là kết quả phân cụm cấu trúc, không tự động tương đương CLB, thời kỳ hoặc quan hệ xã hội thực tế. Mạng trộn người, CLB và đội tuyển nên cần so sánh trong từng loại nút khi diễn giải.',
            'Hai CSV không có thời gian, bằng chứng cho từng cạnh hay điểm tin cậy; không thể xác nhận đồng thời thi đấu, quan hệ nhân quả hoặc độ chính xác trích xuất chỉ bằng thống kê. Dữ liệu có thể gộp nhiều giai đoạn sự nghiệp.',
            '', '## Trực quan hóa',
            'Mở `network.html` trực tiếp: tìm tên/ID, chọn loại nút hoặc quan hệ, bấm nút để xem thông tin và các hàng xóm; kéo nền và cuộn để di chuyển/phóng to. Nhãn cộng đồng, PageRank và các số đo lấy từ toàn mạng; lọc chỉ thay đổi phần hiển thị. Sơ đồ mặc định gộp các quan hệ giữa một cặp nút, bỏ mũi tên để dễ đọc; chọn nút để tra quan hệ có hướng và ID gốc.',
            'Ảnh toàn mạng: `network.png`; biểu đồ top 12: `rankings.png`; mở bằng Gephi: `network.graphml`.',
            '', '## Tài liệu phương pháp',
            '- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.betweenness_centrality.html',
            '- https://neo4j.com/docs/getting-started/data-import/csv-import/',
            '- https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/']
    (BASE/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:stats[k] for k in ['nodes','raw_edges','undirected_unique_pairs','weak_components','louvain_communities','modularity']},ensure_ascii=False),flush=True)

if __name__=='__main__': main()
