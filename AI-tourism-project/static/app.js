let activeTrip = null;
let installPrompt = null;

const authForm = document.querySelector("#authForm");
const authStatus = document.querySelector("#authStatus");
const planBtn = document.querySelector("#planBtn");
const results = document.querySelector("#results");
const selectedPlace = document.querySelector("#selectedPlace");
const safetyList = document.querySelector("#safetyList");
const bookBtn = document.querySelector("#bookBtn");
const bookingStatus = document.querySelector("#bookingStatus");
const gpsBtn = document.querySelector("#gpsBtn");
const gpsStatus = document.querySelector("#gpsStatus");
const chatForm = document.querySelector("#chatForm");
const chatInput = document.querySelector("#chatInput");
const chatLog = document.querySelector("#chatLog");
const installBtn = document.querySelector("#installBtn");

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/service-worker.js").catch(() => {});
  });
}

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  installPrompt = event;
  installBtn.hidden = false;
});

installBtn.addEventListener("click", async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  installBtn.hidden = true;
});

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: {"Content-Type": "application/json"},
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    name: document.querySelector("#name").value,
    email: document.querySelector("#email").value,
    password: document.querySelector("#password").value,
    location: document.querySelector("#location").value,
    preferences: getInterests(),
  };

  try {
    const data = await api("/api/signup", {method: "POST", body: JSON.stringify(payload)});
    authStatus.textContent = `${data.message}. Welcome, ${data.user.name}.`;
  } catch (error) {
    try {
      const data = await api("/api/login", {
        method: "POST",
        body: JSON.stringify({email: payload.email, password: payload.password}),
      });
      authStatus.textContent = `${data.message}. Welcome back, ${data.user.name}.`;
    } catch (loginError) {
      authStatus.textContent = loginError.message;
    }
  }
});

function getInterests() {
  return [...document.querySelectorAll(".chips input:checked")].map((item) => item.value);
}

function card(title, lines) {
  return `<div class="mini-card"><strong>${title}</strong>${lines.map((line) => `<div>${line}</div>`).join("")}</div>`;
}

function renderTrip(trip) {
  activeTrip = trip;
  selectedPlace.textContent = trip.destination;
  results.classList.remove("empty");

  const places = trip.places.map((place) => card(place.name, [`${place.type}`, `${place.time}`, `Cost: Rs.${place.cost}`])).join("");
  const hotels = trip.hotels.map((hotel) => card(hotel.name, [`${hotel.area}`, `Rs.${hotel.price}/night`, `Rating ${hotel.rating}`])).join("");
  const restaurants = trip.restaurants.map((restaurant) => card(restaurant.name, [`${restaurant.cuisine}`, restaurant.area, `Avg Rs.${restaurant.avg_cost}`])).join("");
  const days = trip.day_plan.map((day) => card(`Day ${day.day}`, [day.morning, day.afternoon, day.evening, day.route, day.time_schedule, `Estimated cost Rs.${day.estimated_cost}`])).join("");

  results.innerHTML = `
    <div class="result-block"><h4>Places Suggested</h4><div class="cards">${places}</div></div>
    <div class="result-block"><h4>Hotels Suggested</h4><div class="cards">${hotels}</div></div>
    <div class="result-block"><h4>Restaurants Nearby</h4><div class="cards">${restaurants}</div></div>
    <div class="result-block"><h4>Day-wise Trip Planner</h4><div class="cards">${days}</div></div>
  `;

  safetyList.innerHTML = trip.safety.map((item) => `<p>${item}</p>`).join("") + trip.alerts.map((item) => `<p>${item}</p>`).join("");
}

planBtn.addEventListener("click", async () => {
  const payload = {
    destination: document.querySelector("#destination").value,
    budget: document.querySelector("#budget").value,
    days: document.querySelector("#days").value,
    interests: getInterests(),
  };
  results.textContent = "Generating recommendations...";
  results.classList.add("empty");

  try {
    const trip = await api("/api/recommend", {method: "POST", body: JSON.stringify(payload)});
    renderTrip(trip);
  } catch (error) {
    results.textContent = error.message;
  }
});

bookBtn.addEventListener("click", async () => {
  const itemName = document.querySelector("#bookingItem").value;
  if (!itemName) {
    bookingStatus.textContent = "Enter a hotel or service name.";
    return;
  }

  try {
    const data = await api("/api/book", {
      method: "POST",
      body: JSON.stringify({
        item_name: itemName,
        destination: document.querySelector("#destination").value,
        date: document.querySelector("#bookingDate").value,
        type: document.querySelector("#bookingType").value,
      }),
    });
    bookingStatus.textContent = `${data.message}: ${data.booking.item_name}`;
  } catch (error) {
    bookingStatus.textContent = error.message;
  }
});

gpsBtn.addEventListener("click", () => {
  if (!navigator.geolocation) {
    gpsStatus.textContent = "GPS is not supported in this browser.";
    return;
  }

  navigator.geolocation.getCurrentPosition(
    (position) => {
      gpsStatus.textContent = `Nearby suggestions enabled at ${position.coords.latitude.toFixed(4)}, ${position.coords.longitude.toFixed(4)}.`;
    },
    () => {
      gpsStatus.textContent = "Location permission denied. You can still use destination-based suggestions.";
    }
  );
});

function addChatMessage(message, type) {
  const node = document.createElement("div");
  node.className = type;
  node.textContent = message;
  chatLog.appendChild(node);
  chatLog.scrollTop = chatLog.scrollHeight;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;

  addChatMessage(message, "user");
  chatInput.value = "";
  addChatMessage("Checking your travel issue...", "bot");

  try {
    const data = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({message, destination: document.querySelector("#destination").value}),
    });
    chatLog.lastChild.textContent = data.answer;
  } catch (error) {
    chatLog.lastChild.textContent = "Chat support is temporarily unavailable. For emergency safety, call 112.";
  }
});

async function loadNotifications() {
  try {
    const notifications = await api("/api/notifications");
    document.querySelector("#notifications").innerHTML = notifications.map((item) => `<p><strong>${item.title}:</strong> ${item.message}</p>`).join("");
  } catch {
    document.querySelector("#notifications").textContent = "Notifications unavailable.";
  }
}

loadNotifications();
