(() => {
  const get = id => document.getElementById(`network-${id}`);
  const canvas = get("canvas");
  const status = get("status");
  const retry = get("retry");
  const numbers = new Intl.NumberFormat("vi-VN");
  const kinds = {Person: "Cá nhân", Club: "Câu lạc bộ", NationalTeam: "Đội tuyển"};
  const normalize = text => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replaceAll("đ", "d").trim();

  function optionList(select, items) {
    for (const [value, label] of items) {
      const option = graphElement("option", "", label);
      option.value = value;
      select.append(option);
    }
  }

  function explore({nodes, edges}) {
    const filters = [get("search"), get("kind"), get("relation"), get("evidence")];
    const related = get("related");
    const picker = get("node");
    const detail = get("detail");
    const zoomIn = get("zoom-in"), zoomOut = get("zoom-out"), fit = get("fit");
    const context = canvas.getContext("2d");
    const relations = [...new Set(edges.map(edge => edge.relation))].sort();
    const communities = new Set(nodes.map(node => node.community).filter(value => value != null));
    const sizes = {nodes: nodes.length, edges: edges.length, relations: relations.length, communities: communities.size};
    for (const [key, count] of Object.entries(sizes)) {
      document.getElementById(`stat-${key}`).textContent = numbers.format(count);
    }
    optionList(get("kind"), [...new Set(nodes.map(node => node.entity_type))].map(kind => [kind, kinds[kind] || kind]));
    optionList(get("relation"), relations.map(relation => [relation, graphRelationLabels[relation] || relation]));
    optionList(get("evidence"), [...new Set(edges.map(edge => edge.evidence_status).filter(Boolean))].sort()
      .map(value => [value, graphEvidenceLabels[value] || value]));

    const byId = new Map();
    const savedPositions = nodes.some(node => Number.isFinite(node.x) && Number.isFinite(node.y));
    nodes.sort((a, b) => a.name.localeCompare(b.name, "vi") || a.id.localeCompare(b.id));
    nodes.forEach((node, index) => {
      if (!Number.isFinite(node.x) || !Number.isFinite(node.y)) {
        const angle = index * 2.39996;
        const spread = savedPositions ? 1.05 : Math.sqrt((index + 1) / nodes.length);
        node.x = Math.cos(angle) * spread;
        node.y = Math.sin(angle) * spread;
      }
      node.search = normalize(`${node.name} ${node.id}`);
      byId.set(node.id, node);
    });

    let visible = [], connections = [];
    let searchCenter = null, autoFit = true;
    let selectedNode = null, selectedConnection = null;
    let width = 1, height = 1, zoom = 1, panX = 0, panY = 0;
    let pendingFrame = false;
    let pointer = null;

    function updateFilters() {
      const [search, kind, relation, evidence] = filters.map(control => control.value);
      const query = normalize(search);
      const focus = query || kind;
      const matches = nodes.filter(node => (!kind || node.entity_type === kind) && node.search.includes(query));
      const anchors = new Set(matches.map(node => node.id));
      searchCenter = query && matches.length === 1 ? matches[0] : null;
      const matchingEdges = edges.filter(edge => (!relation || edge.relation === relation)
        && (!evidence || edge.evidence_status === evidence)
        && (!focus || (related.checked
          ? anchors.has(edge.source) || anchors.has(edge.target)
          : anchors.has(edge.source) && anchors.has(edge.target))));
      const ids = new Set(query || (!relation && !evidence) ? anchors : []);
      const pairs = new Map();
      for (const edge of matchingEdges) {
        ids.add(edge.source);
        ids.add(edge.target);
        const [first, second] = [edge.source, edge.target].sort();
        const key = `${first}/${second}`;
        if (!pairs.has(key)) pairs.set(key, {first, second, edges: []});
        pairs.get(key).edges.push(edge);
      }
      connections = [...pairs.values()];
      visible = nodes.filter(node => ids.has(node.id));
      picker.replaceChildren(graphElement("option", "", "Chọn một nút"));
      picker.firstElementChild.value = "";
      optionList(picker, visible.map(node => [node.id, `${node.name} · ${node.id}`]));
      picker.disabled = !visible.length;
      if ((selectedNode && !ids.has(selectedNode)) || selectedConnection || detail.querySelector(".network-outside")) {
        selectNode(null);
      }
      picker.value = selectedNode || "";
      status.textContent = `${numbers.format(visible.length)} nút · ${numbers.format(matchingEdges.length)} cạnh đang hiển thị`;
      fitView();
    }

    function point(node) {
      const scale = Math.min(width, height) * .43 * zoom;
      const radius = Math.min(13, 2.4 + 62 * Math.sqrt(node.pagerank || 0)) * Math.min(1.8, Math.sqrt(zoom));
      return {x: width / 2 + panX + node.x * scale, y: height / 2 + panY + node.y * scale, radius};
    }

    function redraw() {
      if (pendingFrame) return;
      pendingFrame = true;
      requestAnimationFrame(() => {
        pendingFrame = false;
        draw();
      });
    }

    function draw() {
      context.clearRect(0, 0, width, height);
      const positions = new Map(visible.map(node => [node.id, point(node)]));
      const active = selectedNode || selectedConnection;
      const nearby = new Set(selectedNode ? [selectedNode] : []);
      const highlighted = [];
      context.beginPath();
      for (const pair of connections) {
        const {first, second} = pair;
        if (first === selectedNode || second === selectedNode || pair === selectedConnection) {
          highlighted.push(pair);
          nearby.add(first);
          nearby.add(second);
        } else {
          const a = positions.get(first), b = positions.get(second);
          context.moveTo(a.x, a.y);
          context.lineTo(b.x, b.y);
        }
      }
      context.strokeStyle = active ? "#34425550" : "#677e9a3d";
      context.lineWidth = .6;
      context.stroke();
      context.strokeStyle = "#87e0c1";
      context.lineWidth = 1.15;
      for (const {first, second, edges: linked} of highlighted) {
        const a = positions.get(first), b = positions.get(second);
        context.beginPath();
        context.moveTo(a.x, a.y);
        context.lineTo(b.x, b.y);
        if (linked.some(edge => edge.directed && edge.source === first)) arrow(a, b);
        if (linked.some(edge => edge.directed && edge.source === second)) arrow(b, a);
        context.stroke();
      }
      for (const node of visible) {
        const {x, y, radius} = positions.get(node.id);
        context.globalAlpha = active && !nearby.has(node.id) ? .2 : 1;
        context.beginPath();
        context.arc(x, y, radius, 0, Math.PI * 2);
        context.fillStyle = node.community == null ? "#a7b2c5" : `hsl(${node.community * 137.5 % 360} 70% 67%)`;
        context.fill();
        if (node.id === selectedNode || (selectedConnection && nearby.has(node.id))) {
          context.strokeStyle = "#fff";
          context.lineWidth = 2;
          context.stroke();
        }
        if (node.id === selectedNode || (selectedConnection && nearby.has(node.id)) || (!active && node.pagerank >= .013)) {
          context.font = "12px system-ui";
          context.fillStyle = "#eef1f8";
          context.fillText(node.name, x + radius + 4, y + 3);
        }
      }
      context.globalAlpha = 1;
    }

    function arrow(from, to) {
      const angle = Math.atan2(to.y - from.y, to.x - from.x);
      const x = to.x - (to.radius + 2) * Math.cos(angle), y = to.y - (to.radius + 2) * Math.sin(angle);
      for (const turn of [-.52, .52]) {
        context.moveTo(x, y);
        context.lineTo(x - 7 * Math.cos(angle + turn), y - 7 * Math.sin(angle + turn));
      }
    }

    function selectNode(node, center = false) {
      const outside = node && !visible.some(item => item.id === node.id);
      selectedNode = outside ? null : node?.id || null;
      selectedConnection = null;
      picker.value = selectedNode || "";
      if (!node) {
        detail.replaceChildren(graphElement("p", "ag-caption", "Chọn một nút để xem chân dung hoặc chọn một cạnh để xem quan hệ."));
      } else {
        const content = graphElement("div", "ag-selection");
        detail.replaceChildren(graphElement("h3", "", node.name), content);
        if (outside) {
          detail.prepend(graphElement("p", "ag-caption network-outside", "Nút này nằm ngoài bộ lọc hiện tại."));
        } else if (center) {
          autoFit = false;
          zoom = Math.max(zoom, 1.8);
          const scale = Math.min(width, height) * .43 * zoom;
          panX = -node.x * scale;
          panY = -node.y * scale;
        }
        loadGraphProfile(content, node, next => selectNode(byId.get(next.id) || next, true));
      }
      redraw();
    }

    function selectConnection(pair) {
      selectedNode = null;
      selectedConnection = pair;
      picker.value = "";
      const endpoints = graphElement("div", "network-endpoints");
      for (const id of new Set([pair.first, pair.second])) {
        const node = byId.get(id);
        const button = graphElement("button", "", node.name);
        button.type = "button";
        button.addEventListener("click", () => selectNode(node));
        endpoints.append(button);
      }
      const list = graphElement("ul", "network-edge-list");
      for (const edge of pair.edges) {
        const row = graphElement("li");
        const direction = edge.directed === false ? "—" : "→";
        const names = `${byId.get(edge.source).name} ${direction} ${byId.get(edge.target).name}`;
        row.append(graphElement("strong", "", graphRelationLabels[edge.relation] || edge.relation),
          graphElement("p", "", names), graphElement("p", "ag-caption", [
            yearSpan(edge.start_time, edge.end_time), graphEvidenceLabels[edge.evidence_status],
          ].filter(Boolean).join(" · ")));
        const link = graphWikiLink(edge.evidence_url, "Nguồn Wikipedia");
        if (link) row.append(link);
        list.append(row);
      }
      detail.replaceChildren(graphElement("h3", "", "Quan hệ giữa hai nút"), endpoints, list);
      redraw();
    }

    function pickAt(x, y) {
      const hits = visible.map(node => {
        const p = point(node);
        return {node, distance: Math.hypot(p.x - x, p.y - y), radius: p.radius};
      }).filter(hit => hit.distance <= hit.radius + 3).sort((a, b) => a.distance - b.distance);
      if (hits.length) {
        selectNode(hits[0].node);
        return;
      }
      let closest = null, best = 6;
      for (const pair of connections) {
        if (selectedNode && pair.first !== selectedNode && pair.second !== selectedNode) continue;
        const a = point(byId.get(pair.first)), b = point(byId.get(pair.second));
        const dx = b.x - a.x, dy = b.y - a.y;
        const lengthSquared = dx * dx + dy * dy;
        if (!lengthSquared) continue;
        const fraction = Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / lengthSquared));
        const distance = Math.hypot(x - a.x - dx * fraction, y - a.y - dy * fraction);
        if (distance < best) {
          closest = pair;
          best = distance;
        }
      }
      if (closest) selectConnection(closest);
      else selectNode(null);
    }

    function changeZoom(factor, x = width / 2, y = height / 2) {
      autoFit = false;
      const next = Math.min(10, Math.max(.4, zoom * factor));
      const ratio = next / zoom;
      panX = x - width / 2 - (x - width / 2 - panX) * ratio;
      panY = y - height / 2 - (y - height / 2 - panY) * ratio;
      zoom = next;
      redraw();
    }

    function fitView() {
      autoFit = true;
      zoom = 1;
      panX = panY = 0;
      if (visible.length && visible.length < nodes.length) {
        const xs = visible.map(node => node.x), ys = visible.map(node => node.y);
        const left = Math.min(...xs), right = Math.max(...xs);
        const top = Math.min(...ys), bottom = Math.max(...ys);
        const cx = searchCenter?.x ?? (left + right) / 2;
        const cy = searchCenter?.y ?? (top + bottom) / 2;
        const dx = Math.max(cx - left, right - cx);
        const dy = Math.max(cy - top, bottom - cy);
        const base = Math.min(width, height) * .43;
        zoom = Math.min(10, Math.max(1, width / 2 - 32) / (dx * base),
          Math.max(1, height / 2 - 64) / (dy * base));
        panX = -cx * base * zoom;
        panY = -cy * base * zoom;
      }
      redraw();
    }

    new ResizeObserver(() => {
      const box = canvas.getBoundingClientRect();
      width = box.width;
      height = box.height;
      const pixels = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = width * pixels;
      canvas.height = height * pixels;
      context.setTransform(pixels, 0, 0, pixels, 0, 0);
      if (autoFit) fitView();
      else redraw();
    }).observe(canvas);
    canvas.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0) return;
      pointer = {id: event.pointerId, x: event.offsetX, y: event.offsetY, panX, panY, moved: false};
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", event => {
      if (pointer?.id !== event.pointerId) return;
      const dx = event.offsetX - pointer.x, dy = event.offsetY - pointer.y;
      pointer.moved ||= Math.hypot(dx, dy) > 4;
      if (!pointer.moved) return;
      autoFit = false;
      canvas.classList.add("is-dragging");
      panX = pointer.panX + dx;
      panY = pointer.panY + dy;
      redraw();
    });
    canvas.addEventListener("pointerup", event => {
      if (pointer?.id !== event.pointerId) return;
      if (!pointer.moved) pickAt(event.offsetX, event.offsetY);
      pointer = null;
      canvas.classList.remove("is-dragging");
    });
    canvas.addEventListener("lostpointercapture", () => {
      pointer = null;
      canvas.classList.remove("is-dragging");
    });
    canvas.addEventListener("wheel", event => {
      event.preventDefault();
      changeZoom(Math.exp(-event.deltaY * .0015), event.offsetX, event.offsetY);
    }, {passive: false});

    filters[0].addEventListener("input", updateFilters);
    filters.slice(1).forEach(control => control.addEventListener("change", updateFilters));
    related.addEventListener("change", updateFilters);
    picker.addEventListener("change", () => selectNode(byId.get(picker.value), true));
    get("reset").addEventListener("click", () => {
      filters.forEach(control => { control.value = ""; });
      related.checked = related.defaultChecked;
      selectNode(null);
      updateFilters();
    });
    zoomIn.addEventListener("click", () => changeZoom(1.3));
    zoomOut.addEventListener("click", () => changeZoom(1 / 1.3));
    fit.addEventListener("click", fitView);
    for (const control of [get("filters"), zoomIn, zoomOut, fit]) control.disabled = false;
    updateFilters();
  }

  async function load() {
    retry.hidden = true;
    status.textContent = "Đang tải dữ liệu từ Neo4j…";
    try {
      const response = await fetch("/api/network/overview");
      if (!response.ok) throw new Error(String(response.status));
      explore(await response.json());
    } catch {
      status.textContent = "Chưa tải được đồ thị từ Neo4j.";
      retry.hidden = false;
    }
  }

  retry.addEventListener("click", load);
  load();
})();
