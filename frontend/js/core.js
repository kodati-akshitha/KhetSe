// core.js - app state, helper functions and the render() function
var STEPS = ["Placed", "Accepted", "Packed", "Out for delivery", "Delivered"];
var S = {
  user: JSON.parse(localStorage.getItem("ks_user") || "null"),
  role: null, scr: "home", tab: "shop", kind: "small",
  pend: null, devOtp: null, cart: {}, cache: {}, file: null, editingProduct: null, busy: false
};
if (S.user && getToken()) { S.role = S.user.role; S.tab = S.role === "farmer" ? "add" : "shop"; } else { S.user = null; }

function $(id) { return document.getElementById(id); }
function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
function inr(n) { return "₹" + Number(n).toLocaleString("en-IN"); }
function toast(m) { var t = $("toast"); t.textContent = m; t.style.display = "block"; clearTimeout(toast.h); toast.h = setTimeout(function () { t.style.display = "none"; }, 2800); }
function picOf(p) {
  var image = p.image_url;
  if (!image && p.category === "Fruits") image = "/uploads/catalog/fruit-assortment.jpg";
  if (!image && p.category === "Vegetables") image = "/uploads/catalog/vegetable-assortment.jpg";
  return image
    ? '<img loading="lazy" decoding="async" alt="' + esc(p.name) + '" src="' + esc(image) + '">'
    : "🌱";
}
function go(scr, role) { if (role) S.role = role; S.scr = scr; S.devOtp = null; window.scrollTo(0, 0); render(); }
function logout() { localStorage.removeItem("ks_token"); localStorage.removeItem("ks_user"); S.user = null; S.cart = {}; S.scr = "home"; render(); }
function setTab(t) { S.tab = t; render(); }
function stepBar(s) { return '<div class="steps">' + STEPS.map(function (x, i) { return '<i class="' + (i <= s ? "on" : "") + '" title="' + x + '"></i>'; }).join("") + "</div>"; }
function lines(o) { return o.items.map(function (i) { return esc(i.name) + " × " + i.qty + " " + esc(i.unit); }).join(", "); }

async function render() {
  var who = $("who"), nav = $("nav"), app = $("app");
  if (who) who.innerHTML = S.user ? '<span class="mute">' + esc(S.user.name) + " (" + S.role + ')</span> <button class="btn alt sm" onclick="logout()">Log out</button>' : "";
  var tabs = [];
  if (S.user) {
    tabs = S.role === "customer"
      ? [["shop", "Shop"], ["cart", "Cart (" + Object.keys(S.cart).length + ")"], ["orders", "Track orders"], ["inbox", "SMS and email"]]
      : [["add", "Add product"], ["mine", "My products"], ["forders", "Orders"]];
  }
  if (nav) nav.innerHTML = tabs.map(function (t) {
    var action = t[0] === "add" ? "startAdd()" : "setTab('" + t[0] + "')";
    return '<button class="' + (S.tab === t[0] ? "on" : "") + '" onclick="' + action + '">' + t[1] + "</button>";
  }).join("");
  app.className = (!S.user && S.scr === "home") ? "" : "inner";   // home page uses the full width design
  var views = S.user
    ? { shop: shop, cart: cart, orders: orders, inbox: inbox, add: add, mine: mine, forders: forders }[S.tab]
    : { home: home, reg: reg, login: login, otp: otpView }[S.scr];
  try { app.innerHTML = await views(); }
  catch (e) { toast(e.message); if (!getToken()) { S.user = null; S.scr = "login"; render(); } }
}
