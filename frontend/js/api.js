// api.js - one helper that talks to the FastAPI backend
function getToken() { return localStorage.getItem("ks_token"); }

async function api(path, method, body) {
  var opts = { method: method || "GET", headers: {} };
  var token = getToken();
  if (token) opts.headers["Authorization"] = "Bearer " + token;
  if (body instanceof FormData) {
    opts.body = body;                                   // browser sets the content type
  } else if (body) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  var res = await fetch("/api" + path, opts);
  var data = await res.json().catch(function () { return {}; });
  if (!res.ok) {
    if (res.status === 401 && token) { localStorage.removeItem("ks_token"); localStorage.removeItem("ks_user"); }
    var d = data.detail;
    throw new Error(typeof d === "string" ? d : "Please check the details you entered");
  }
  return data;
}
