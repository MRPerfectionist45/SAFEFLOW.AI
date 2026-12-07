
const API = "/api/v1/dashboard";
const PROCESSING_API = "/api/v1/processing";

let overviewData = null;
let reportData = null;
let alertData = [];
let zoneData = {};

let crowdChart = null;
let analyticsChart = null;

let activeAlertFilter = "all";
let activeProcessingJob = null;
let processingPollTimer = null;

// ============================================================
// DOM HELPERS
// ============================================================

const $ = (id) => document.getElementById(id);

const number = (value) =>
  Number(value ?? 0).toLocaleString("en-IN");

const safe = (value, fallback = "—") =>
  value === null || value === undefined || value === ""
    ? fallback
    : value;

const timeLabel = (seconds) => {
  const n = Number(seconds || 0);
  const mins = Math.floor(n / 60);
  const secs = Math.floor(n % 60);

  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
};

function toast(message) {
  const el = $("toast");

  if (!el) return;

  el.textContent = message;
  el.classList.add("show");

  clearTimeout(toast.timer);

  toast.timer = setTimeout(() => {
    el.classList.remove("show");
  }, 2600);
}

function setText(id, value) {
  const el = $(id);

  if (el) {
    el.textContent = safe(value);
  }
}

// ============================================================
// API REQUEST HELPERS
// ============================================================

async function getJSON(path) {
  const response = await fetch(`${API}/${path}`, {
    headers: {
      Accept: "application/json"
    }
  });

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;

    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {}

    throw new Error(detail);
  }

  return response.json();
}

async function processingRequest(path, options = {}) {
  const response = await fetch(
    `${PROCESSING_API}/${path}`,
    options
  );

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;

    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {}

    throw new Error(detail);
  }

  return response.json();
}

// ============================================================
// DASHBOARD OVERVIEW
// ============================================================

function renderOverview(data) {
  overviewData = data;

  setText("kpiDetections", number(data.total_people_detected));
  setText("kpiCurrent", number(data.current_crowd_count));
  setText("kpiPeak", number(data.maximum_crowd_count));
  setText("kpiAlerts", number(data.total_alerts));
  setText("kpiHighAlerts", number(data.high_severity_alerts));

  setText("averageCount", safe(data.average_crowd_count));
  setText("crowdTrend", safe(data.crowd_trend));
  setText("trackedIds", number(data.unique_tracked_ids));

  setText("videoName", data.video);
  setText("monitorVideoName", data.video);
  setText("reportVideo", data.video);

  setText("monitorCurrent", number(data.current_crowd_count));
  setText("monitorPeak", number(data.maximum_crowd_count));
  setText("monitorTracks", number(data.unique_tracked_ids));
  setText("monitorDetections", number(data.total_people_detected));

  setText("analyticsAverage", safe(data.average_crowd_count));
  setText("analyticsPeak", number(data.maximum_crowd_count));
  setText("analyticsTracks", number(data.unique_tracked_ids));

  setText("navAlertCount", number(data.total_alerts));
}

// ============================================================
// CROWD TIMELINE CHARTS
// ============================================================

function renderTimeline(timeline) {
  const labels = timeline.map(item =>
    timeLabel(item.timestamp_seconds)
  );

  const values = timeline.map(item =>
    Number(item.people_count || 0)
  );

  const options = {
    responsive: true,
    maintainAspectRatio: false,

    interaction: {
      intersect: false,
      mode: "index"
    },

    plugins: {
      legend: {
        display: false
      },

      tooltip: {
        backgroundColor: "#1b2b38",
        padding: 10,

        titleFont: {
          size: 10
        },

        bodyFont: {
          size: 10
        },

        callbacks: {
          title: items => `Time ${items[0].label}`
        }
      }
    },

    scales: {
      x: {
        grid: {
          display: false
        },

        ticks: {
          color: "#9aa4ac",
          maxTicksLimit: 8,
          font: {
            size: 9
          }
        },

        border: {
          display: false
        }
      },

      y: {
        beginAtZero: true,

        grid: {
          color: "#edf0f2"
        },

        ticks: {
          color: "#9aa4ac",
          precision: 0,
          font: {
            size: 9
          }
        },

        border: {
          display: false
        }
      }
    }
  };

  const datasets = {
    labels,

    datasets: [{
      data: values,
      borderColor: "#4386a6",
      backgroundColor: "rgba(67,134,166,.10)",
      borderWidth: 2,
      pointRadius: 0,
      pointHoverRadius: 4,
      fill: true,
      tension: 0.32
    }]
  };

  if (crowdChart) crowdChart.destroy();
  if (analyticsChart) analyticsChart.destroy();

  if ($("crowdChart")) {
    crowdChart = new Chart($("crowdChart"), {
      type: "line",
      data: datasets,
      options
    });
  }

  if ($("analyticsChart")) {
    analyticsChart = new Chart($("analyticsChart"), {
      type: "line",
      data: datasets,
      options
    });
  }
}

// ============================================================
// ZONE MONITORING
// ============================================================

function statusClass(status) {
  const s = String(status || "normal").toLowerCase();

  return s === "critical"
    ? "critical"
    : s === "warning"
      ? "warning"
      : "normal";
}

function renderZones(payload) {
  zoneData = payload.zones || {};

  const entries = Object.entries(zoneData);

  setText("zoneCountTag", `${entries.length} AREAS`);

  if (!entries.length) {
    $("zoneGrid").innerHTML =
      '<div class="panel empty-state">No zone data is present in this report.</div>';

    $("zoneMiniList").innerHTML =
      '<div class="empty-state">No zone data available.</div>';

    return;
  }

  $("zoneMiniList").innerHTML = entries.map(([key, z]) => {
    const pct = Math.max(
      0,
      Number(z.latest_occupancy_percent ?? z.occupancy_percent ?? 0)
    );

    const status = statusClass(z.status);

    return `
      <div class="zone-mini">
        <div class="zone-letter">${key}</div>

        <div>
          <div class="zone-mini-name">Zone ${key}</div>

          <div class="progress ${status}">
            <span style="width:${Math.min(100, pct)}%"></span>
          </div>
        </div>

        <div class="zone-mini-value">${Math.round(pct)}%</div>
      </div>
    `;
  }).join("");

  $("zoneGrid").innerHTML = entries.map(([key, z]) => {
    const count = Number(
      z.latest_count ?? z.current_count ?? z.people_count ?? 0
    );

    const capacity = Number(z.capacity ?? 0);

    const pct = Math.max(
      0,
      Number(
        z.latest_occupancy_percent ??
        z.occupancy_percent ??
        (capacity ? count / capacity * 100 : 0)
      )
    );

    const status = statusClass(
      z.status ||
      (pct >= 100 ? "critical" : pct >= 80 ? "warning" : "normal")
    );

    const label = status === "critical"
      ? "AT CAPACITY"
      : status === "warning"
        ? "NEAR CAPACITY"
        : "NORMAL";

    return `
      <article class="zone-card">

        <div class="zone-card-top">
          <div class="zone-card-title">
            <div class="zone-letter">${key}</div>

            <div>
              <strong>Zone ${key}</strong>
              <small>${safe(z.name, "Monitored area")}</small>
            </div>
          </div>

          <span class="zone-status ${status}">
            ${label}
          </span>
        </div>

        <div class="zone-occupancy">
          <strong>${Math.round(pct)}%</strong>
          <span>occupancy</span>
        </div>

        <div class="progress ${status}">
          <span style="width:${Math.min(100, pct)}%"></span>
        </div>

        <div class="zone-detail">
          <span>People detected: <b>${count}</b></span>
          <span>Capacity: <b>${capacity || "—"}</b></span>
        </div>

        <div class="zone-detail">
          <span>Peak count: ${safe(z.peak_count, "—")}</span>
          <span>Frames monitored: ${safe(z.frames_monitored, "—")}</span>
        </div>

      </article>
    `;
  }).join("");
}

// ============================================================
// ALERT MANAGEMENT
// ============================================================

function severityBadge(severity) {
  const s = String(severity || "warning").toLowerCase();

  return `
    <span class="severity ${s === "high" ? "high" : "warning"}">
      ${s.toUpperCase()}
    </span>
  `;
}

function alertRows(alerts) {
  if (!alerts.length) {
    return `
      <tr>
        <td colspan="5" class="empty-cell">
          No alerts match this filter.
        </td>
      </tr>
    `;
  }

  return alerts.map(a => `
    <tr>
      <td>
        <span class="event-name">
          ${safe(a.type, "Safety event").replaceAll("_", " ")}
        </span>
        <br>
        <span class="muted">${safe(a.message, "")}</span>
      </td>

      <td>${severityBadge(a.severity)}</td>

      <td>${timeLabel(a.timestamp_seconds)}</td>

      <td>${safe(a.people_count, "—")}</td>

      <td>
        <span class="status-active">
          ${safe(a.status, "active")}
        </span>
      </td>
    </tr>
  `).join("");
}

function renderAlerts(payload) {
  alertData = payload.alerts || [];

  setText("alertCountTag", `${alertData.length} EVENTS`);
  setText("alertFilterCount", `${alertData.length} total`);

  $("recentAlerts").innerHTML = alertRows(
    alertData.slice(0, 4)
  );

  renderAlertFilter();
}

function renderAlertFilter() {
  const filtered = activeAlertFilter === "all"
    ? alertData
    : alertData.filter(a =>
        String(a.severity).toLowerCase() === activeAlertFilter
      );

  $("allAlerts").innerHTML = alertRows(filtered);

  setText("alertFilterCount", `${filtered.length} shown`);
}

// ============================================================
// DASHBOARD DATA REFRESH
// ============================================================

async function refreshDashboard() {
  const refresh = $("refreshBtn");

  if (refresh) {
    refresh.classList.add("spinning");
  }

  try {
    const [
      overview,
      report,
      alerts,
      zones,
      timeline
    ] = await Promise.all([
      getJSON("overview"),
      getJSON("report"),
      getJSON("alerts"),
      getJSON("zones"),
      getJSON("timeline")
    ]);

    reportData = report;

    renderOverview(overview);
    renderZones(zones);
    renderAlerts(alerts);

    renderTimeline(timeline.timeline || []);

    $("reportPreview").textContent =
      JSON.stringify(report, null, 2);

    $("lastUpdated").textContent =
      `Updated ${new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit"
      })}`;

    $("currentDate").textContent =
      new Date().toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
      });

    $("apiUrlLabel").textContent =
      `${window.location.origin}${API}`;

  } catch (error) {
    toast(`Could not load dashboard: ${error.message}`);

    $("lastUpdated").textContent = "API data unavailable";

    console.error("SAFEFLOW dashboard:", error);

  } finally {
    if (refresh) {
      refresh.classList.remove("spinning");
    }
  }
}

// ============================================================
// VIDEO UPLOAD AND PROCESSING
// ============================================================

function updateProcessingUI(status, progress, detail) {
  const percentage = Math.max(
    0,
    Math.min(100, Number(progress) || 0)
  );

  setText("processingStatusText", status);
  setText("processingPercent", `${percentage}%`);
  setText("processingDetail", detail);

  const bar = $("processingProgressBar");

  if (bar) {
    bar.style.width = `${percentage}%`;
  }
}

function resetProcessedVideo() {
  const player = $("processedVideoPlayer");

  if (player) {
    player.pause();
    player.removeAttribute("src");
    player.load();
    player.hidden = true;
  }

  if ($("videoEmptyState")) {
    $("videoEmptyState").hidden = false;
  }

  setText("videoOutputStatus", "WAITING");
}

function uploadButtonState(enabled) {
  const uploadButton = $("uploadVideoBtn");
  const fileInput = $("videoFileInput");

  if (uploadButton) {
    uploadButton.disabled =
      !enabled || !fileInput || !fileInput.files.length;
  }

  if (fileInput) {
    fileInput.disabled = !enabled;
  }
}

async function uploadVideo() {
  const fileInput = $("videoFileInput");
  const uploadButton = $("uploadVideoBtn");

  if (!fileInput || !uploadButton) return;

  const file = fileInput.files[0];

  if (!file) {
    toast("Please select an MP4 video first.");
    return;
  }

  if (!file.name.toLowerCase().endsWith(".mp4")) {
    toast("Please select an MP4 video.");
    return;
  }

  if (file.type && file.type !== "video/mp4") {
    toast("Selected file is not recognized as MP4.");
    return;
  }

  if (file.size > 500 * 1024 * 1024) {
    toast("Video exceeds the 500 MB limit.");
    return;
  }

  if (activeProcessingJob) {
    toast("A video is already being processed.");
    return;
  }

  if (processingPollTimer) {
    clearTimeout(processingPollTimer);
    processingPollTimer = null;
  }

  uploadButton.disabled = true;
  fileInput.disabled = true;

  resetProcessedVideo();

  updateProcessingUI(
    "Uploading video...",
    0,
    "Please wait while your video is uploaded."
  );

  const formData = new FormData();

  formData.append("file", file);

  try {
    const response = await processingRequest("upload", {
      method: "POST",
      body: formData
    });

    const job = response.job;

    activeProcessingJob = job.job_id;

    updateProcessingUI(
      "Video uploaded",
      0,
      "Your video has been queued for AI processing."
    );

    toast("Video uploaded successfully.");

    pollProcessingJob(job.job_id);

  } catch (error) {
    uploadButtonState(true);

    updateProcessingUI(
      "Upload failed",
      0,
      error.message
    );

    toast(`Upload failed: ${error.message}`);
  }
}

// ============================================================
// PROCESSING JOB STATUS POLLING
// ============================================================

async function pollProcessingJob(jobId) {
  try {
    const job = await processingRequest(`jobs/${jobId}`);

    const progress = Number(job.progress || 0);

    if (job.status === "queued") {
      updateProcessingUI(
        "Queued",
        progress,
        "Waiting for the processing engine."
      );

    } else if (job.status === "processing") {
      updateProcessingUI(
        "AI processing in progress",
        progress,
        `${number(job.processed_frames)} of ${number(job.total_frames)} frames processed.`
      );

    } else if (job.status === "completed") {

      updateProcessingUI(
        "Processing completed",
        100,
        "Your annotated video is ready."
      );

      const player = $("processedVideoPlayer");

      player.src =
        `${job.video_url}?t=${Date.now()}`;

      player.hidden = false;

      $("videoEmptyState").hidden = false;

      player.load();

      setText("videoOutputStatus", "READY");
      setText(
        "monitorVideoName",
        job.filename || "Processed video"
      );

      activeProcessingJob = null;

      uploadButtonState(true);

      toast("Video processing completed successfully.");

      // Refresh all dashboard metrics using the newest report.
      await refreshDashboard();

      return;

    } else if (job.status === "failed") {

      throw new Error(
        job.error || "Video processing failed."
      );

    } else {

      throw new Error(
        `Unknown processing status: ${job.status}`
      );
    }

    processingPollTimer = setTimeout(
      () => pollProcessingJob(jobId),
      1500
    );

  } catch (error) {

    activeProcessingJob = null;

    uploadButtonState(true);

    updateProcessingUI(
      "Processing failed",
      0,
      error.message
    );

    toast(`Processing error: ${error.message}`);

    console.error("SAFEFLOW processing:", error);
  }
}

// ============================================================
// VIDEO FILE SELECTION
// ============================================================

function initializeVideoUpload() {
  const fileInput = $("videoFileInput");
  const uploadButton = $("uploadVideoBtn");

  if (!fileInput || !uploadButton) {
    console.warn("Video upload elements were not found.");
    return;
  }

  fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];

    if (!file) {
      setText("selectedFileName", "No video selected");
      uploadButton.disabled = true;
      return;
    }

    setText("selectedFileName", file.name);

    const validFile =
      file.name.toLowerCase().endsWith(".mp4");

    const validSize =
      file.size <= 500 * 1024 * 1024;

    uploadButton.disabled =
      !validFile ||
      !validSize ||
      Boolean(activeProcessingJob);

    if (!validFile) {
      toast("Please select an MP4 video.");

    } else if (!validSize) {
      toast("Maximum upload size is 500 MB.");

    } else {
      updateProcessingUI(
        "Video selected",
        0,
        "Ready to upload and analyze."
      );
    }
  });

  uploadButton.addEventListener("click", uploadVideo);
}

// ============================================================
// NAVIGATION
// ============================================================

const pageNames = {
  overview: "Good afternoon",
  monitoring: "Live monitoring",
  analytics: "Analytics",
  zones: "Zone monitoring",
  alerts: "Safety alerts",
  reports: "Reports",
  settings: "Settings"
};

function showPage(name) {
  document.querySelectorAll(".page").forEach(page => {
    page.classList.toggle(
      "active",
      page.id === `page-${name}`
    );
  });

  document.querySelectorAll(".nav-link[data-page]").forEach(button => {
    button.classList.toggle(
      "active",
      button.dataset.page === name
    );
  });

  setText(
    "pageTitle",
    pageNames[name] || "SAFEFLOW.AI"
  );

  setText(
    "crumb",
    name.replaceAll("-", " ").toUpperCase()
  );

  $("sidebar").classList.remove("open");

  if (name === "analytics" && reportData) {
    setTimeout(() => {
      if (analyticsChart) {
        analyticsChart.resize();
      }
    }, 30);
  }
}

// ============================================================
// EVENT LISTENERS
// ============================================================

document.querySelectorAll(".nav-link[data-page]").forEach(button => {
  button.addEventListener("click", () => {
    showPage(button.dataset.page);
  });
});

document.querySelectorAll("[data-go]").forEach(button => {
  button.addEventListener("click", () => {
    showPage(button.dataset.go);
  });
});

document.querySelectorAll(".filter-btn").forEach(button => {
  button.addEventListener("click", () => {
    activeAlertFilter = button.dataset.filter;

    document.querySelectorAll(".filter-btn").forEach(b => {
      b.classList.toggle("active", b === button);
    });

    renderAlertFilter();
  });
});

$("refreshBtn").addEventListener(
  "click",
  refreshDashboard
);

$("mobileMenu").addEventListener("click", () => {
  $("sidebar").classList.toggle("open");
});

$("downloadReport").addEventListener("click", () => {
  if (!reportData) {
    return toast("Report is not loaded yet.");
  }

  const blob = new Blob(
    [JSON.stringify(reportData, null, 2)],
    { type: "application/json" }
  );

  const url = URL.createObjectURL(blob);

  const a = document.createElement("a");

  a.href = url;
  a.download = "safeflow-analytics-report.json";

  a.click();

  URL.revokeObjectURL(url);

  toast("Report download started.");
});

// ============================================================
// APPLICATION INITIALIZATION
// ============================================================

initializeVideoUpload();
refreshDashboard();
