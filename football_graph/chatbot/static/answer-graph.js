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

function graphElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function graphWikiLink(value, label) {
  if (!value || !URL.canParse(value)) return null;
  const url = new URL(value);
  if (url.protocol !== "https:" || !/(^|\.)wikipedia\.org$/i.test(url.hostname)) return null;
  const link = graphElement("a", "", label);
  link.href = url.href;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

const graphRelationLabels = {
  PLAYED_FOR: "Thi đấu cho", LOANED_TO: "Cho mượn", YOUTH_TRAINED_AT: "Đào tạo trẻ tại",
  NATIONAL_TEAM_AFFILIATION: "Thuộc đội tuyển", HEAD_COACH_OF: "Huấn luyện viên trưởng",
  ASSISTANT_COACH_OF: "Trợ lý huấn luyện viên", YOUTH_COACH_OF: "Huấn luyện đội trẻ",
  TEAMMATE_AT_CLUB: "Đồng đội tại CLB", COACHED_PLAYER: "Huấn luyện cầu thủ",
  CALLED_UP_PLAYER: "Triệu tập cầu thủ", PROMOTED_PLAYER: "Đôn cầu thủ lên đội một",
  FAVORED_AT_CLUB: "Trọng dụng tại CLB", FAVORED_IN_NATIONAL_TEAM: "Trọng dụng tại đội tuyển",
  TRANSFERRED_TO: "Chuyển đến", TRANSFER_BETWEEN_CLUBS: "Chuyển nhượng giữa hai CLB",
  LOAN_BETWEEN_CLUBS: "Cho mượn giữa hai CLB",
};
const graphEvidenceLabels = {
  infobox_source_supported: "Có nguồn Infobox", needs_evidence: "Thiếu dẫn chứng",
  needs_identity_review: "Cần đối chiếu định danh", nlp_evidence_needs_review: "Cần đối chiếu trích xuất",
  source_evidence_needs_review: "Cần đối chiếu nguồn",
};
const graphNumber = new Intl.NumberFormat("vi-VN", {maximumSignificantDigits: 5});

function yearSpan(start, end) {
  if (start && end) return start === end ? String(start) : `${start}–${end}`;
  if (start) return `bắt đầu năm ${start}, chưa rõ năm kết thúc`;
  if (end) return `kết thúc năm ${end}, chưa rõ năm bắt đầu`;
  return "chưa xác định thời gian";
}

function profileMetrics(metrics, total) {
  if (!metrics) return graphElement("p", "ag-caption", "Chưa có chỉ số cho nút này.");
  const section = graphElement("section", "ag-profile-section");
  const list = graphElement("dl");
  for (const [label, value] of [
    ["PageRank", graphNumber.format(metrics.pagerank)], ["Hạng PageRank", metrics.rank + " / " + graphNumber.format(total)],
    ["Cộng đồng Louvain", metrics.community], ["k-core", metrics.kcore], ["Bậc", metrics.degree],
    ["Bậc vào", metrics.in_degree], ["Bậc ra", metrics.out_degree],
    ["Betweenness", metrics.betweenness], ["Closeness", metrics.closeness],
  ]) {
    if (value == null) continue;
    list.append(graphElement("dt", "", label), graphElement("dd", "", typeof value === "number" ? graphNumber.format(value) : value));
  }
  section.append(graphElement("h5", "", "Chỉ số trên toàn đồ thị"), list);
  return section;
}

function profileIdentity(node) {
  const identity = graphElement("div", "ag-identity");
  const roles = [];
  if (node.has_player_role || node.labels?.includes("Player")) roles.push("Cầu thủ");
  if (node.has_coach_role || node.labels?.includes("Coach")) roles.push("Huấn luyện viên");
  const kind = {Club: "Câu lạc bộ", NationalTeam: "Đội tuyển", Person: "Cá nhân"}[node.entity_type] || "Thực thể";
  identity.append(graphElement("p", "ag-caption", [kind, ...roles, node.id].join(" · ")));
  const wiki = graphWikiLink(node.wikipedia || node.Wikipedia_URL, "Trang Wikipedia");
  if (wiki) identity.append(wiki);
  return identity;
}

function profileRelations(url, profile, onNode) {
  const section = graphElement("section", "ag-profile-section");
  section.append(graphElement("h5", "", "Quan hệ trực tiếp trong Neo4j"));
  if (!profile.relation_counts.length) {
    section.append(graphElement("p", "ag-caption", "Nút này chưa có quan hệ trực tiếp."));
    return section;
  }
  const filter = graphElement("select");
  filter.setAttribute("aria-label", "Loại quan hệ trực tiếp");
  filter.append(graphElement("option", "", "Tất cả loại quan hệ"));
  filter.firstElementChild.value = "";
  for (const {relation, total} of profile.relation_counts) {
    const option = graphElement("option", "", `${graphRelationLabels[relation] || relation} (${total})`);
    option.value = relation;
    filter.append(option);
  }
  const list = graphElement("ul", "ag-neighbors");
  const status = graphElement("p", "ag-caption");
  status.setAttribute("role", "status");
  const next = graphElement("button", "ag-more", "Xem thêm quan hệ");
  next.type = "button";
  let nextOffset;
  let request = 0;

  function show(page, append) {
    if (!append) list.replaceChildren();
    for (const {node, relation, direction, relationship} of page.neighbors) {
      const row = graphElement("li");
      const title = graphElement("button", "ag-neighbor", node.name);
      title.type = "button";
      title.addEventListener("click", () => onNode(node));
      const arrow = {incoming: "←", outgoing: "→", undirected: "—"}[direction];
      const label = graphRelationLabels[relation] || relation;
      const evidence = graphEvidenceLabels[relationship.evidence_status];
      const metadata = [`${arrow} ${label}`, yearSpan(relationship.start_time, relationship.end_time), evidence];
      row.append(title, graphElement("p", "ag-caption", metadata.filter(Boolean).join(" · ")));
      const source = graphWikiLink(relationship.evidence_url, "Nguồn quan hệ");
      if (source) row.append(source);
      list.append(row);
    }
    nextOffset = page.next_offset;
    next.textContent = "Xem thêm quan hệ";
    next.hidden = nextOffset == null;
    status.textContent = `${list.children.length} / ${page.total} quan hệ`;
  }

  async function load(offset) {
    const current = ++request;
    next.disabled = true;
    status.textContent = "Đang tải quan hệ…";
    if (offset === 0) list.replaceChildren();
    const params = new URLSearchParams({offset: String(offset)});
    if (filter.value) params.set("relation", filter.value);
    try {
      const response = await fetch(`${url}?${params}`);
      if (!response.ok) throw new Error(String(response.status));
      const page = await response.json();
      if (current === request) show(page, offset > 0);
    } catch {
      if (current === request) {
        status.textContent = "Chưa tải được quan hệ trực tiếp.";
        next.textContent = "Thử lại";
        next.hidden = false;
        nextOffset = offset;
      }
    } finally {
      if (current === request) next.disabled = false;
    }
  }

  filter.addEventListener("change", () => load(0));
  next.addEventListener("click", () => load(nextOffset));
  section.append(filter, list, status, next);
  show(profile, false);
  return section;
}

async function loadGraphProfile(content, node, onNode) {
  const root = "/api/network/nodes/" + encodeURIComponent(node.id);
  content.append(profileIdentity(node), graphElement("p", "ag-caption", "Đang tải chân dung nút…"));
  try {
    const url = root + "/profile";
    const response = await fetch(url);
    if (!response.ok) throw new Error(String(response.status));
    const profile = await response.json();
    content.replaceChildren(profileIdentity(profile.node), profileMetrics(profile.metrics, profile.total_nodes),
      profileRelations(url, profile, onNode));
  } catch {
    content.replaceChildren(profileIdentity(node));
    try {
      const response = await fetch(root);
      if (!response.ok) throw new Error(String(response.status));
      const metrics = await response.json();
      content.append(profileMetrics(metrics, metrics.total_nodes));
    } catch {
      content.append(profileMetrics(null));
    }
    content.append(graphElement("p", "ag-caption", "Chưa tải được quan hệ trực tiếp từ Neo4j."));
  }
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
