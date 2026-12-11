// Build one view per returned path, preserving its traversal order and edge direction.
function answerPaths(response) {
  if (response.paths?.length) {
    const nodes = new Map(response.nodes.map(node => [node.id, node]));
    const edges = new Map(response.edges.map(edge => [edge.id, edge]));
    const sources = new Map(response.sources.map(source => [source.id, source]));
    return response.paths.map(path => ({
      nodes: path.node_ids.map(id => nodes.get(id)),
      edges: path.steps.map(step => {
        const edge = edges.get(step.edge_id);
        return { ...edge, sources: edge.source_ids.map(id => sources.get(id)) };
      }),
    }));
  }
  function relationship(data, relation, source, target) {
    return {
      relation, source, target, directed: data.directed, start_year: data.start_time, end_year: data.end_time,
      sources: data.evidence_url ? [{ url: data.evidence_url }] : [],
    };
  }
  const paths = [];
  for (const item of response.evidence || []) {
    if (item.kind === "relationship") {
      paths.push({nodes: [item.source, item.target], edges: [
        relationship(item.relationship, item.relation, item.source.id, item.target.id),
      ]});
    } else if (item.kind === "shared_club") {
      paths.push({nodes: [item.first, item.club, item.second], edges: [
        relationship(item.first_edge, item.first_relation, item.first.id, item.club.id),
        relationship(item.second_edge, item.second_relation, item.second.id, item.club.id),
      ]});
    } else if (item.kind === "path") {
      paths.push({nodes: item.nodes, edges: item.edges.map((edge, i) =>
        relationship(edge, item.relations[i], edge.source, edge.target))});
    } else if (item.kind === "entity") {
      paths.push({nodes: [item.entity], edges: []});
    }
  }
  return paths;
}

function answerGraph(response) {
  const paths = answerPaths(response);
  if (!paths.length) return null;

  function element(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  const panel = element("section", "answer-graph");
  panel.lang = "vi";
  panel.setAttribute("aria-label", "Đồ thị con của câu trả lời");
  const bar = element("div", "ag-heading");
  bar.append(element("h3", "", "Đồ thị con"));
  const body = element("div", "ag-body");
  const rail = element("div", "ag-rail");
  const details = element("div", "ag-detail");
  details.setAttribute("aria-live", "polite");
  body.append(rail, details);
  panel.append(bar, body);

  function inspect(button, title) {
    for (const item of rail.querySelectorAll("button")) {
      item.setAttribute("aria-pressed", String(item === button));
    }
    const content = element("div", "ag-selection");
    details.replaceChildren(element("h4", "", title), content);
    return content;
  }

  const number = new Intl.NumberFormat("vi-VN", {maximumSignificantDigits: 5});
  async function inspectNode(button, node) {
    const content = inspect(button, node.name);
    content.textContent = "Đang tải chỉ số…";
    try {
      const res = await fetch("/api/network/nodes/" + encodeURIComponent(node.id));
      if (!res.ok) throw new Error(String(res.status));
      const m = await res.json();
      const list = element("dl");
      for (const [label, value] of [
        ["PageRank", number.format(m.pagerank)], ["Hạng PageRank", m.rank + " / " + number.format(m.total_nodes)],
        ["Cộng đồng Louvain", m.community], ["k-core", m.kcore],
      ]) {
        list.append(element("dt", "", label), element("dd", "", value));
      }
      content.replaceChildren(element("p", "ag-caption", "Chỉ số trên toàn đồ thị"), list);
    } catch {
      content.textContent = "Chưa tải được chỉ số cho nút này.";
    }
  }

  function inspectEdge(button, edge, from, to, arrow) {
    const content = inspect(button, edge.relation);
    content.append(element("p", "", from.name + " " + arrow + " " + to.name),
      element("p", "ag-caption", yearSpan(edge.start_year, edge.end_year)));
    let linked = false;
    for (const source of edge.sources) {
      if (!source?.url || !URL.canParse(source.url)) continue;
      const url = new URL(source.url);
      if (url.protocol !== "https:" || !/(^|\.)wikipedia\.org$/i.test(url.hostname)) continue;
      const link = element("a", "", source.revision_id ? "Wikipedia · " + source.revision_id : "Mở nguồn Wikipedia");
      link.href = url.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      if (source.text) content.append(element("blockquote", "", source.text));
      content.append(link);
      linked = true;
    }
    if (!linked) content.append(element("p", "ag-caption", "Cạnh này chưa có liên kết nguồn."));
  }

  function draw(path) {
    rail.replaceChildren();
    for (const [i, node] of path.nodes.entries()) {
      const btn = element("button", "ag-node", node.name);
      btn.type = "button";
      btn.dataset.type = node.entity_type;
      btn.addEventListener("click", () => inspectNode(btn, node));
      rail.append(btn);
      const edge = path.edges[i];
      if (!edge) continue;
      const next = path.nodes[i + 1];
      let arrow = "—", direction = "unknown";
      if (edge.directed !== false && edge.source === node.id && edge.target === next.id) {
        arrow = "→"; direction = "forward";
      } else if (edge.directed !== false && edge.source === next.id && edge.target === node.id) {
        arrow = "←"; direction = "reverse";
      }
      const segment = element("button", "ag-edge", edge.relation);
      segment.type = "button";
      segment.dataset.direction = direction;
      segment.setAttribute("aria-label", node.name + " " + arrow + " " + next.name + " · " + edge.relation);
      segment.addEventListener("click", () => inspectEdge(segment, edge, node, next, arrow));
      rail.append(segment);
    }
    inspectNode(rail.firstElementChild, path.nodes[0]);
  }

  if (paths.length > 1) {
    const select = element("select");
    select.setAttribute("aria-label", "Chọn đường đi");
    paths.forEach((path, i) => {
      const option = element("option", "", "Đường " + (i + 1) + "/" + paths.length + " · " +
        path.nodes.map(node => node.name).join(" · "));
      select.append(option);
    });
    select.addEventListener("change", () => draw(paths[select.selectedIndex]));
    bar.append(select);
  } else {
    bar.append(element("span", "ag-caption", paths[0].nodes.length + " nút · " + paths[0].edges.length + " cạnh"));
  }
  draw(paths[0]);
  return panel;
}
