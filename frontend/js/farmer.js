// farmer.js - add product (photo + voice), my products, orders
function add() {
  var p = S.editingProduct;
  var category = p ? p.category : "Vegetables";
  var kind = p ? p.kind : "small";
  var unit = p ? p.unit : "kg";
  var preview = p && p.image_url
    ? '<img class="prev" alt="' + esc(p.name) + '" src="' + esc(p.image_url) + '">'
    : "No photo";
  var categories = ["Vegetables", "Fruits", "Grains", "Dairy"].map(function (value) {
    return '<option' + (value === category ? " selected" : "") + '>' + value + '</option>';
  }).join("");
  var kinds = [["small", "Small pack"], ["bulk", "Bulk"]].map(function (option) {
    return '<option value="' + option[0] + '"' + (option[0] === kind ? " selected" : "") + '>' + option[1] + '</option>';
  }).join("");
  var units = ["kg", "quintal", "dozen", "litre"].map(function (value) {
    return '<option' + (value === unit ? " selected" : "") + '>' + value + '</option>';
  }).join("");
  return '<h2>' + (p ? "Edit product" : "Add a product") + '</h2><div class="card"><div class="bar"><div class="prev" id="prev">' + preview + '</div><div>' +
    '<p class="mute" style="margin-top:0">Step 1. Add a photo of the product.</p><input type="file" accept="image/jpeg,image/png,image/webp" onchange="photo(this)"></div></div>' +
    '<p class="mute">Step 2. Say the details if you do not want to type. Example: “tomatoes, 40 kg, 30 rupees per kg”.</p>' +
    '<div class="bar"><select id="lang"><option value="en-IN">English</option><option value="hi-IN">Hindi</option><option value="te-IN">Telugu</option></select>' +
    '<button class="btn alt" id="mic" type="button" onclick="rec()">🎤 Record voice</button><button class="btn" type="button" onclick="fill()">Fill details with AI</button></div>' +
    '<textarea id="tx" rows="2" placeholder="Your words appear here. You can also type them."></textarea>' +
    '<p class="mute">Step 3. Check the details and publish.</p><form class="f" onsubmit="return publish(event)">' +
    '<input id="n" placeholder="Product name" value="' + esc(p ? p.name : "") + '" required>' +
    '<select id="c">' + categories + '</select>' +
    '<select id="t" onchange="$(\'mn\').style.display=this.value==\'bulk\'?\'\':\'none\'">' + kinds + '</select>' +
    '<select id="u">' + units + '</select>' +
    '<input id="p" type="number" min="1" placeholder="Price in ₹ per unit" value="' + esc(p ? p.price : "") + '" required>' +
    '<input id="s" type="number" min="1" placeholder="Quantity available" value="' + esc(p ? p.stock : "") + '" required>' +
    '<input id="q" placeholder="Quality" value="' + esc(p ? p.quality : "Fresh quality") + '">' +
    '<input id="mn" type="number" min="1" placeholder="Minimum bulk order" value="' + esc(p ? p.min_qty : 1) +
    '" style="display:' + (kind === "bulk" ? "" : "none") + '">' +
    '<button class="btn">' + (p ? "Save changes" : "Publish product") + '</button>' +
    (p ? '<button class="btn alt" type="button" onclick="cancelEdit()">Cancel</button>' : "") + '</form></div>';
}
function photo(el) {
  S.file = el.files[0] || null;
  if (S.file) $("prev").innerHTML = '<img class="prev" alt="Preview" src="' + URL.createObjectURL(S.file) + '">';
}
var RC = null;
function rec() {
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { toast("Voice is not supported in this browser. Please type instead."); return; }
  if (RC) { RC.stop(); return; }
  RC = new SR(); RC.lang = $("lang").value; RC.interimResults = false; $("mic").textContent = "⏹ Stop recording";
  RC.onresult = function (e) { $("tx").value = Array.prototype.map.call(e.results, function (r) { return r[0].transcript; }).join(" "); fill(); };
  RC.onerror = function () { toast("Microphone not available. Please type instead."); };
  RC.onend = function () { RC = null; var m = $("mic"); if (m) m.textContent = "🎤 Record voice"; };
  RC.start();
}
async function fill() {
  var text = $("tx").value.trim();
  if (text.length < 2) { toast("Record or type the details first"); return; }
  try {
    var r = await api("/products/ai-fill", "POST", { text: text });
    if (r.name) $("n").value = r.name;
    if (r.price) $("p").value = r.price;
    if (r.stock) $("s").value = r.stock;
    $("u").value = r.unit; $("t").value = r.kind; $("mn").style.display = r.kind === "bulk" ? "" : "none";
    toast("Details filled. Please check them.");
  } catch (err) { toast(err.message); }
}
async function publish(e) {
  e.preventDefault();
  var fd = new FormData();
  fd.append("name", $("n").value); fd.append("category", $("c").value); fd.append("kind", $("t").value); fd.append("unit", $("u").value);
  fd.append("price", $("p").value); fd.append("stock", $("s").value); fd.append("min_qty", $("mn").value || 1);
  fd.append("quality", $("q").value);
  if (S.file) fd.append("image", S.file);
  try {
    if (S.editingProduct) await api("/products/" + S.editingProduct.id, "PUT", fd);
    else await api("/products", "POST", fd);
    S.file = null; S.editingProduct = null; toast("Product saved"); setTab("mine");
  }
  catch (err) { toast(err.message); }
  return false;
}
async function mine() {
  var m = await api("/products/mine");
  m.forEach(function (p) { S.cache[p.id] = p; });
  return '<h2>My products</h2><div class="card">' + (m.length ? m.map(function (p) {
    return '<div class="row"><div style="display:flex;gap:10px;align-items:center"><span class="pic" style="width:60px">' + picOf(p) + '</span><div><b>' + esc(p.name) +
      '</b> <span class="badge">' + esc(p.category) + '</span><div class="mute">' + inr(p.price) + " per " + esc(p.unit) + " · " + p.stock + ' left</div></div></div>' +
      '<button class="btn alt sm" onclick="editProduct(' + p.id + ')">Edit</button>' +
      '<button class="btn alt sm" onclick="removeProduct(' + p.id + ')">Remove</button></div>';
  }).join("") : '<div class="empty">No products yet. Use “Add product”.</div>') + "</div>";
}
function editProduct(id) {
  S.editingProduct = S.cache[id];
  S.file = null;
  setTab("add");
}
function startAdd() {
  S.editingProduct = null;
  S.file = null;
  setTab("add");
}
function cancelEdit() {
  S.editingProduct = null;
  S.file = null;
  setTab("mine");
}
async function removeProduct(id) {
  try {
    await api("/products/" + id, "DELETE");
    delete S.cache[id];
    render();
  } catch (err) { toast(err.message); }
}
async function forders() {
  var os = await api("/orders/farmer");
  return "<h2>Orders</h2>" + (os.length ? os.map(function (o) {
    return '<div class="card" style="margin-bottom:12px"><div class="row"><b>' + o.code + '</b><span class="badge ' + (o.status === 4 ? "ok" : "") + '">' + o.status_text + "</span></div>" + stepBar(o.status) +
      "<div>" + lines(o) + '</div><div class="mute">' + esc(o.customer_name) + " · " + esc(o.customer_phone) + " · " + esc(o.address) + "</div>" +
      "<p><b>" + inr(o.total) + '</b> <span class="mute">· ' + (o.paid ? "Paid" : "Collect on delivery") + "</span></p>" +
      (o.status < 4 ? '<button class="btn sm" onclick="nextStatus(' + o.id + ')">Mark as ' + STEPS[o.status + 1] + "</button>" : "") + "</div>";
  }).join("") : '<div class="empty">No orders yet.</div>');
}
async function nextStatus(id) {
  try { await api("/orders/" + id + "/next", "PATCH"); render(); } catch (err) { toast(err.message); }
}
