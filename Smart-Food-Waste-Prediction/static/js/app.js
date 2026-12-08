// Frontend logic: call the Flask API, render charts, and handle form submissions.
let weekdayChart = null;
let availableFoods = [];

// Keep API requests in one helper so errors are displayed consistently.
async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

function todayString() {
  return new Date().toISOString().slice(0, 10);
}

async function loadDashboard() {
  const data = await api("/api/dashboard");
  document.getElementById("preparedMetric").textContent = data.total_prepared.toLocaleString();
  document.getElementById("consumedMetric").textContent = data.total_consumed.toLocaleString();
  document.getElementById("wastedMetric").textContent = data.total_wasted.toLocaleString();
  document.getElementById("wastePercentMetric").textContent = `${data.waste_percent}%`;
}

async function loadFoods() {
  availableFoods = await api("/api/foods");
  const choices = document.getElementById("foodChoices");
  const analysis = document.getElementById("analysisFood");
  const datalist = document.getElementById("foodList");
  choices.innerHTML = "";
  analysis.innerHTML = "";
  datalist.innerHTML = "";

  availableFoods.forEach((food, index) => {
    const label = document.createElement("label");
    label.className = "food-choice";
    label.innerHTML = `<input type="checkbox" value="${escapeHtml(food.food_item)}" ${index < 4 ? "checked" : ""}> ${escapeHtml(food.food_item)}`;
    choices.appendChild(label);

    const option = document.createElement("option");
    option.value = food.food_item;
    option.textContent = `${food.food_item} (${food.unit})`;
    analysis.appendChild(option);

    const dataOption = document.createElement("option");
    dataOption.value = food.food_item;
    datalist.appendChild(dataOption);
  });
  if (availableFoods.length) loadWeekdayAnalysis();
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

async function loadWeekdayAnalysis() {
  const food = document.getElementById("analysisFood").value;
  if (!food) return;
  const venue = document.getElementById("venueType").value;
  const data = await api(`/api/weekday-analysis?food_item=${encodeURIComponent(food)}&venue_type=${encodeURIComponent(venue)}`);
  const labels = data.days.map(day => day.day);
  const values = data.days.map(day => day.average_wasted);
  const context = document.getElementById("weekdayChart");
  if (weekdayChart) weekdayChart.destroy();
  weekdayChart = new Chart(context, {
    type: "bar",
    data: { labels, datasets: [{ label: `Average waste (${availableFoods.find(x => x.food_item === food)?.unit || "unit"})`, data: values, backgroundColor: "#4a9b70", borderRadius: 6 }] },
    options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
  });
  const highest = data.highest_waste_day;
  document.getElementById("highestWasteDay").textContent = highest
    ? `${highest.day} has the highest average waste for ${food}: ${highest.average_wasted}.`
    : "No weekday data available yet.";
}

async function loadRecords() {
  const records = await api("/api/records");
  const body = document.getElementById("recordsBody");
  body.innerHTML = "";
  records.slice(-12).reverse().forEach(record => {
    const row = document.createElement("tr");
    row.innerHTML = `<td>${escapeHtml(record.date)}</td><td>${escapeHtml(record.venue_type)}</td><td>${escapeHtml(record.food_item)}</td><td>${record.quantity_prepared} ${escapeHtml(record.unit)}</td><td>${record.quantity_consumed} ${escapeHtml(record.unit)}</td><td>${record.quantity_wasted} ${escapeHtml(record.unit)}</td>`;
    body.appendChild(row);
  });
}

document.getElementById("predictionForm").addEventListener("submit", async event => {
  event.preventDefault();
  const resultArea = document.getElementById("predictionResults");
  resultArea.textContent = "Calculating predictions…";
  const selected = [...document.querySelectorAll("#foodChoices input:checked")].map(input => {
    const match = availableFoods.find(food => food.food_item === input.value);
    return { food_item: input.value, unit: match?.unit || "kg" };
  });
  try {
    const data = await api("/api/predict", {
      method: "POST",
      body: JSON.stringify({
        target_date: document.getElementById("targetDate").value,
        venue_type: document.getElementById("venueType").value,
        attendance: document.getElementById("attendance").value,
        weather: document.getElementById("weather").value,
        is_holiday: document.getElementById("holiday").checked,
        safety_buffer_percent: document.getElementById("buffer").value,
        food_items: selected
      })
    });
    resultArea.innerHTML = `<div class="result-grid">${data.results.map(item => `
      <article class="result-card">
        <h3>${escapeHtml(item.food_item)}</h3>
        <p>Predicted consumption: <strong>${item.predicted_consumption} ${escapeHtml(item.unit)}</strong></p>
        <p>Recommended preparation: <strong>${item.recommended_preparation} ${escapeHtml(item.unit)}</strong></p>
        <p>Estimated leftover: <strong>${item.estimated_leftover} ${escapeHtml(item.unit)}</strong></p>
        <p>Safety buffer: ${item.safety_buffer_percent}%</p>
        ${item.limited_history ? '<p class="warning">Limited history: treat this forecast carefully and review it before preparing food.</p>' : ''}
      </article>`).join("")}</div>`;
  } catch (error) {
    resultArea.textContent = error.message;
  }
});

document.getElementById("recordForm").addEventListener("submit", async event => {
  event.preventDefault();
  const message = document.getElementById("recordMessage");
  const foodName = document.getElementById("recordFood").value.trim();
  try {
    const result = await api("/api/records", {
      method: "POST",
      body: JSON.stringify({
        date: document.getElementById("recordDate").value,
        venue_type: document.getElementById("recordVenue").value,
        food_item: foodName,
        unit: document.getElementById("recordUnit").value,
        attendance: document.getElementById("recordAttendance").value,
        weather: document.getElementById("recordWeather").value,
        is_holiday: document.getElementById("recordHoliday").checked,
        quantity_prepared: document.getElementById("recordPrepared").value,
        quantity_consumed: document.getElementById("recordConsumed").value
      })
    });
    message.textContent = `${result.message} Estimated waste: ${result.quantity_wasted}.`;
    document.getElementById("recordForm").reset();
    document.getElementById("recordDate").value = todayString();
    await refreshAll();
  } catch (error) {
    message.textContent = error.message;
  }
});

document.getElementById("analysisFood").addEventListener("change", loadWeekdayAnalysis);
document.getElementById("venueType").addEventListener("change", loadWeekdayAnalysis);

async function refreshAll() {
  await Promise.all([loadDashboard(), loadRecords(), loadFoods()]);
}

// Set sensible default dates and load the dashboard when the page opens.
document.getElementById("targetDate").value = todayString();
document.getElementById("recordDate").value = todayString();
refreshAll().catch(error => console.error(error));
