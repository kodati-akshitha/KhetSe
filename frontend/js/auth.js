// auth.js - choose role, register, login with OTP
function home() {
  return `
  <section class="role-selection">
    <div class="welcome-heading">
      <span class="welcome-tag">🌱 WELCOME TO KHETSE</span>
      <h1>Welcome to KhetSe. <span>Who are you?</span></h1>
      <p>Connect directly with farmers and enjoy fresh products straight from the farm.</p>
    </div>
    <div class="role-container">

      <div class="role-card farmer-card">
        <div class="role-image">
          <img src="https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=1000" alt="Farmer working in green agricultural fields">
          <span class="image-tag">🌾 FARMER</span>
        </div>
        <div class="role-content">
          <span class="role-label">FOR FARMERS</span>
          <h2>I'm a Farmer</h2>
          <p>Bring your farm products directly to customers. Upload product photos, add prices and grow your business without unnecessary middlemen.</p>
          <ul>
            <li>✓ Register as a farmer</li>
            <li>✓ Add and manage products</li>
            <li>✓ Receive customer orders</li>
            <li>✓ Sell directly to buyers</li>
          </ul>
          <button class="role-button farmer-button" type="button" data-role="farmer" onclick="go('reg','farmer')">Continue as Farmer <span>→</span></button>
        </div>
      </div>

      <div class="role-card customer-card">
        <div class="role-image">
          <img src="https://images.unsplash.com/photo-1542838132-92c53300491e?w=1000" alt="Fresh vegetables and fruits">
          <span class="image-tag customer-tag">🥬 CUSTOMER</span>
        </div>
        <div class="role-content">
          <span class="role-label customer-label">FOR CUSTOMERS</span>
          <h2>I'm a Customer</h2>
          <p>Discover fresh farm products and buy directly from farmers. Enjoy quality produce at fair prices and shop conveniently online.</p>
          <ul>
            <li>✓ Explore fresh products</li>
            <li>✓ Shop vegetables and fruits</li>
            <li>✓ Add products to your cart</li>
            <li>✓ Place and manage orders</li>
          </ul>
          <button class="role-button customer-button" type="button" data-role="customer" onclick="go('reg','customer')">Continue as Customer <span>→</span></button>
        </div>
      </div>

    </div>
    <div class="role-footer"><p>🌿 Fresh from Farms. Fair for Everyone.</p></div>
  </section>`;
}
function reg() {
  return '<div class="card auth"><h2>Register as a ' + S.role + '</h2><form onsubmit="return doReg(event)">' +
    '<input name="name" placeholder="Full name" required><input name="phone" placeholder="10 digit mobile number" pattern="[0-9]{10}" required>' +
    '<input name="email" type="email" placeholder="Email address" required>' +
    '<input name="place" placeholder="' + (S.role === "farmer" ? "Village and district" : "Delivery address") + '" required><button class="btn">Register</button></form>' +
    '<p class="mute">Already registered? <a href="#" onclick="go(\'login\');return false">Log in</a> · <a href="#" onclick="go(\'home\');return false">Change role</a></p></div>';
}
async function doReg(e) {
  e.preventDefault(); var f = e.target;
  try {
    await api("/auth/register", "POST", { role: S.role, name: f.name.value, phone: f.phone.value, email: f.email.value, place: f.place.value });
    toast("Registered. Now log in."); go("login");
  } catch (err) { toast(err.message); }
  return false;
}
function login() {
  return '<div class="card auth"><h2>Log in as a ' + S.role + '</h2><form onsubmit="return doLogin(event)">' +
    '<input name="phone" placeholder="Registered mobile number" pattern="[0-9]{10}" required><button class="btn">Send OTP</button></form>' +
    '<p class="mute">New here? <a href="#" onclick="go(\'reg\');return false">Register</a></p></div>';
}
async function doLogin(e) {
  e.preventDefault(); var phone = e.target.phone.value;
  try {
    var r = await api("/auth/request-otp", "POST", { phone: phone, role: S.role });
    S.pend = phone; S.devOtp = r.dev_otp || null; S.scr = "otp"; render();
  } catch (err) { toast(err.message); }
  return false;
}
function otpView() {
  return '<div class="card auth"><h2>Enter the OTP</h2><p class="mute">An OTP was sent by SMS to ' + esc(S.pend) + '.</p>' +
    (S.devOtp ? '<div class="demo">Test mode: your OTP is <b>' + S.devOtp + "</b></div>" : "") +
    '<form onsubmit="return doOtp(event)" style="margin-top:10px"><input name="o" inputmode="numeric" maxlength="6" placeholder="6 digit OTP" required><button class="btn">Verify and log in</button></form></div>';
}
async function doOtp(e) {
  e.preventDefault();
  try {
    var r = await api("/auth/verify-otp", "POST", { phone: S.pend, role: S.role, otp: e.target.o.value });
    localStorage.setItem("ks_token", r.token); localStorage.setItem("ks_user", JSON.stringify(r.user));
    S.user = r.user; S.tab = S.role === "farmer" ? "add" : "shop"; render();
  } catch (err) { toast(err.message); }
  return false;
}
