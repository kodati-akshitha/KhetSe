// customer.js - shop (small and bulk), cart, payment, order tracking, SMS and email inbox

async function shop() {
  var list = await api("/products?kind=" + S.kind);

  list.forEach(function (p) {
    S.cache[p.id] = p;
  });

  // Product category filter
  var category = S.category || "All";

  var filtered = list.filter(function (p) {
    return category === "All" ||
      String(p.category || "").toLowerCase() === category.toLowerCase();
  });

  return `
    <h2>Fresh Products from Farmers 🌱</h2>
    <p class="mute">
      Buy fresh vegetables and fruits directly from farmers.
    </p>

    <div class="bar">
      <button class="chip ${S.kind === "small" ? "on" : ""}"
        onclick="S.kind='small';S.category='All';render()">
        Small Packs
      </button>

      <button class="chip ${S.kind === "bulk" ? "on" : ""}"
        onclick="S.kind='bulk';S.category='All';render()">
        Bulk Orders
      </button>
    </div>

    <h3>Shop by Category</h3>

    <div class="bar">
      <button class="chip ${category === "All" ? "on" : ""}"
        onclick="S.category='All';render()">All</button>

      <button class="chip ${category === "Vegetables" ? "on" : ""}"
        onclick="S.category='Vegetables';render()">🥕 Vegetables</button>

      <button class="chip ${category === "Fruits" ? "on" : ""}"
        onclick="S.category='Fruits';render()">🍎 Fruits</button>
    </div>

    <div class="grid">
      ${
        filtered.length
        ? filtered.map(function (p) {
            var bulk = p.kind === "bulk";
            var minimum = Number(p.min_qty) || 1;

            return `
              <div class="card">
                <div class="pic">${picOf(p)}</div>

                <div class="name">${esc(p.name)}</div>

                <span class="badge">
                  ${esc(p.category || "Farm Fresh")}
                </span>

                <div class="price">
                  ${inr(p.price)}
                  <span class="mute">per ${esc(p.unit)}</span>
                </div>

                <div class="mute">
                  <b>Farmer:</b> ${esc(p.farmer_name || "Local Farmer")}<br>
                  <b>Village:</b> ${esc(p.village || "Not provided")}<br>
                  <b>Quality:</b> ${esc(p.quality || "Fresh quality")}<br>
                  <b>Available:</b> ${p.stock} ${esc(p.unit)}<br>
                  <b>Minimum order:</b> ${minimum} ${esc(p.unit)}
                </div>

                <p>
                  <button class="btn"
                    onclick="addCart(${p.id})">
                    Add to Cart
                  </button>
                </p>
              </div>
            `;
          }).join("")
        : `
          <div class="empty" style="grid-column:1/-1">
            No ${category === "All" ? "products" : category.toLowerCase()}
            available in this section yet.
          </div>
        `
      }
    </div>
  `;
}

function addCart(id) {
  var p = S.cache[id];
  var minimum = Number(p.min_qty) || 1;

  var n = (S.cart[id] || 0) + minimum;

  if (n > p.stock) {
    toast("Only " + p.stock + " " + p.unit + " available");
    return;
  }

  S.cart[id] = n;
  toast(p.name + " added to cart");
  render();
}

function chg(id, d) {
  var p = S.cache[id];
  var minimum = Number(p.min_qty) || 1;

  var n = (S.cart[id] || 0) + d * minimum;
  if (n > p.stock) {
    toast("No more stock available");
    return;
  }
  if (n < minimum) {
    delete S.cart[id];
  } else {
    S.cart[id] = n;
  }
  render();
}
function cartTotal() { return Object.keys(S.cart).reduce(function (a, id) { return a + S.cache[id].price * S.cart[id]; }, 0); }
function cart() {
  var ids = Object.keys(S.cart);
  if (!ids.length) return '<h2>Your cart</h2><div class="empty">Your cart is empty.<p><button class="btn" onclick="setTab(\'shop\')">Go to shop</button></p></div>';
  return '<h2>Your cart</h2><div class="card">' + ids.map(function (id) {
    var p = S.cache[id];
    return '<div class="row"><div><b>' + esc(p.name) + '</b><div class="mute">' + esc(p.farmer_name) + " · " + inr(p.price) + " per " + esc(p.unit) + "</div></div>" +
      '<div class="qty"><button aria-label="Less" onclick="chg(' + id + ',-1)">−</button><b>' + S.cart[id] + " " + esc(p.unit) + '</b><button aria-label="More" onclick="chg(' + id + ',1)">+</button></div>' +
      "<b>" + inr(p.price * S.cart[id]) + "</b></div>";
  }).join("") + '<div class="row"><b>Total</b><b>' + inr(cartTotal()) + "</b></div></div>" +
    '<h2>Delivery and payment</h2><div class="card"><form class="f" onsubmit="return pay(event)"><input name="addr" value="' + esc(S.user.place) + '" required style="grid-column:1/-1">' +
    '<div class="pay" style="grid-column:1/-1"><label><input type="radio" name="pm" value="Razorpay" checked> Pay online with Razorpay</label><label><input type="radio" name="pm" value="COD"> Pay on delivery</label></div>' +
    '<button class="btn" id="pb">Continue to payment · ' + inr(cartTotal()) + '</button></form><p class="mute">Online payments use Razorpay test mode when test credentials are configured.</p></div>';
}

function loadRazorpay() {
  if (window.Razorpay) return Promise.resolve();
  return new Promise(function (resolve, reject) {
    var script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = resolve;
    script.onerror = function () { reject(new Error("Could not load Razorpay checkout")); };
    document.head.appendChild(script);
  });
}

function orderPlaced() {
  S.cart = {};
  S.busy = false;
  toast("Order confirmed. Check SMS and email.");
  S.tab = "orders";
  render();
}

async function pay(e) {
  e.preventDefault(); if (S.busy) return false;
  var f = e.target;
  var address = f.addr.value;
  var paymentMethod = f.pm.value;
  var items = Object.keys(S.cart).map(function (id) { return { product_id: +id, qty: S.cart[id] }; });
  S.busy = true; $("pb").disabled = true; $("pb").textContent = "Processing payment…";
  try {
    if (paymentMethod === "COD") {
      await api("/orders", "POST", { items: items, address: address, payment_method: "COD" });
      orderPlaced();
      return false;
    }

    var paymentOrder = await api("/payments/razorpay/order", "POST", { items: items });
    await loadRazorpay();
    var verifyingPayment = false;
    var checkout = new Razorpay({
      key: paymentOrder.key_id,
      amount: paymentOrder.amount,
      currency: paymentOrder.currency,
      name: "KhetSe",
      description: "Fresh farm produce",
      order_id: paymentOrder.order_id,
      handler: async function (response) {
        verifyingPayment = true;
        try {
          await api("/orders", "POST", {
            items: items,
            address: address,
            payment_method: "Razorpay",
            razorpay_order_id: response.razorpay_order_id,
            razorpay_payment_id: response.razorpay_payment_id,
            razorpay_signature: response.razorpay_signature
          });
          orderPlaced();
        } catch (err) {
          S.busy = false;
          toast(err.message);
          render();
        }
      },
      modal: {
        ondismiss: function () {
          if (verifyingPayment) return;
          S.busy = false;
          render();
        }
      }
    });
    checkout.on("payment.failed", function (response) {
      S.busy = false;
      toast(response.error.description || "Payment failed. Please try again.");
      render();
    });
    checkout.open();
  } catch (err) {
    S.busy = false;
    toast(err.message);
    render();
  }
  return false;
}
async function orders() {
  var os = await api("/orders/mine");
  return "<h2>Track orders</h2>" + (os.length ? os.map(function (o) {
    return '<div class="card" style="margin-bottom:12px"><div class="row"><b>' + o.code + '</b><span class="badge ' + (o.status === 4 ? "ok" : "") + '">' + o.status_text + "</span></div>" + stepBar(o.status) +
      "<div>" + lines(o) + '</div><div class="mute">Farmer: ' + esc(o.farmer_name) + " · " + o.created_at + "</div><b>" + inr(o.total) + '</b> <span class="mute">· ' + o.payment_method + " · " + (o.paid ? "Paid" : "Pay on delivery") + "</span></div>";
  }).join("") : '<div class="empty">No orders yet.</div>');
}
async function inbox() {
  var m = await api("/notifications");
  return '<h2>SMS and email</h2><p class="mute">Messages sent to you about your orders.</p><div class="card">' +
    (m.length ? m.map(function (x) {
      return '<div class="msg"><span class="badge ' + (x.kind === "SMS" ? "ok" : "") + '">' + x.kind + "</span> <b>" + esc(x.subject) + "</b><div>" + esc(x.body) + '</div><div class="mute">' + x.created_at + "</div></div>";
    }).join("") : '<div class="empty">No messages yet.</div>') + "</div>";
}
