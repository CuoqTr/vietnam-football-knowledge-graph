"""Render the direct network with Pillow (no numerical runtime required)."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from build_topic_network import read_csv

OUT = Path(__file__).resolve().parent / 'topic_network'


def main():
    nodes = {n['id']: n for n in read_csv(OUT / 'people_nodes.csv')}
    edges = read_csv(OUT / 'people_edges.csv')
    coaches = sorted({e['source_id'] for e in edges}, key=lambda k: nodes[k]['name'])
    players = sorted({e['target_id'] for e in edges}, key=lambda k: nodes[k]['name'])
    pos = {k: (570, 260 + i * 950 / max(1, len(coaches)-1)) for i, k in enumerate(coaches)}
    pos.update({k: (1260, 260 + i * 950 / max(1, len(players)-1)) for i, k in enumerate(players)})
    colors = {'CALLED_UP_PLAYER': '#3373b8', 'PROMOTED_PLAYER': '#b56a10',
              'DISCOVERED_PLAYER': '#1b896c', 'FAVORED_PLAYER': '#9044a0'}
    labels = {'CALLED_UP_PLAYER': 'Triệu tập', 'PROMOTED_PLAYER': 'Đôn lên đội một',
              'DISCOVERED_PLAYER': 'Phát hiện', 'FAVORED_PLAYER': 'Trọng dụng (văn bản)'}
    image = Image.new('RGB', (1900, 1480), '#f7f9fc')
    draw = ImageDraw.Draw(image)
    fontpath = Path('C:/Windows/Fonts/arial.ttf')
    font = ImageFont.truetype(str(fontpath), 24)
    small = ImageFont.truetype(str(fontpath), 22)
    title = ImageFont.truetype(str(fontpath.with_name('arialbd.ttf')), 42)
    draw.text((75, 45), 'Mạng cầu thủ – huấn luyện viên Việt Nam', font=title, fill='#20374e')
    draw.text((75, 112), f'{len(edges)} quan hệ trực tiếp có bằng chứng • Bao gồm HLV nước ngoài trực tiếp liên quan cầu thủ Việt Nam', font=small, fill='#4b5968')
    draw.text((570, 190), 'HUẤN LUYỆN VIÊN', font=font, anchor='mm', fill='#20374e')
    draw.text((1260, 190), 'CẦU THỦ', font=font, anchor='mm', fill='#20374e')
    for e in edges:
        x1, y1 = pos[e['source_id']]
        x2, y2 = pos[e['target_id']]
        repeated = sum(o['source_id'] == e['source_id'] and o['target_id'] == e['target_id'] for o in edges) > 1
        offset = 24 if repeated and e['relation'] == 'FAVORED_PLAYER' else 0
        pts = [(x1+(x2-x1)*i/40, y1+(y2-y1)*i/40+offset*math.sin(math.pi*i/40)) for i in range(41)]
        color = colors[e['relation']]
        draw.line(pts, fill=color, width=3)
        angle = math.atan2(pts[-1][1]-pts[-2][1], pts[-1][0]-pts[-2][0])
        tip = (x2-9*math.cos(angle), y2-9*math.sin(angle))
        draw.polygon([tip, (tip[0]-15*math.cos(angle-.45), tip[1]-15*math.sin(angle-.45)),
                           (tip[0]-15*math.cos(angle+.45), tip[1]-15*math.sin(angle+.45))], fill=color)
    for k, (x, y) in pos.items():
        coach = k in coaches
        draw.ellipse((x-8, y-8, x+8, y+8), fill='#20374e' if coach else 'white', outline='#20374e', width=2)
        draw.text((x-20 if coach else x+20, y), nodes[k]['name'].split(' (')[0], font=font,
                  anchor='rm' if coach else 'lm', fill='#20374e')
    for i, (relation, color) in enumerate(colors.items()):
        x, y = 240+(i % 2)*800, 1290+(i // 2)*45
        draw.line((x, y, x+65, y), fill=color, width=5)
        count = sum(e['relation'] == relation for e in edges)
        draw.text((x+80, y), f'{labels[relation]} ({count})', font=font, anchor='lm', fill='#20374e')
    draw.text((75, 1400), 'Nguồn: Wikipedia EN/VI lưu trong dự án. Rà soát bằng trợ lý; chưa kiểm định độc lập.', font=small, fill='#4b5968')
    draw.text((75, 1435), 'Chỉ vẽ phần có quan hệ trực tiếp. Toàn bộ mạng, thời gian và bằng chứng: CSV / GraphML.', font=small, fill='#4b5968')
    image.save(OUT / 'coach_player_network.png')


if __name__ == '__main__':
    main()
