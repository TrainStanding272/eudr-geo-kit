(function () {
  "use strict";

  const EARTH_RADIUS_M = 6378137.0;

  const SAMPLES = {
    point: {
      type: "FeatureCollection",
      features: [{
        type: "Feature",
        properties: { plot_id: "GH-001", commodity: "cocoa", declared_area_ha: 2.4 },
        geometry: { type: "Point", coordinates: [-2.123456, 6.456789] }
      }]
    },
    poly: {
      type: "FeatureCollection",
      features: [{
        type: "Feature",
        properties: { plot_id: "BR-042", commodity: "coffee" },
        geometry: {
          type: "Polygon",
          coordinates: [[
            [-46.633308, -23.550520],
            [-46.630308, -23.550520],
            [-46.630308, -23.547520],
            [-46.633308, -23.547520],
            [-46.633308, -23.550520]
          ]]
        }
      }]
    },
    flawed: {
      type: "FeatureCollection",
      features: [{
        type: "Feature",
        properties: { plot_id: "CI-999", commodity: "cocoa" },
        geometry: {
          type: "Polygon",
          coordinates: [[
            [-5.5512, 6.8123],
            [-5.5512, 6.8155],
            [-5.5478, 6.8155],
            [-5.5478, 6.8123]
          ]]
        }
      }]
    }
  };

  function decimalPlaces(n) {
    const s = String(n);
    if (!s.includes(".")) return 0;
    return s.split(".")[1].replace(/0+$/, "").length;
  }

  function round6(n) {
    return Math.round(n * 1e6) / 1e6;
  }

  // Signed spherical ring area in square metres (positive = CCW per RFC 7946 exterior ring)
  function ringSignedAreaM2(ring) {
    if (!Array.isArray(ring) || ring.length < 3) return 0;
    let total = 0;
    const n = ring.length;
    for (let i = 0; i < n; i++) {
      const p1 = ring[i];
      const p2 = ring[(i + 1) % n];
      const lon1 = p1[0] * Math.PI / 180;
      const lat1 = p1[1] * Math.PI / 180;
      const lon2 = p2[0] * Math.PI / 180;
      const lat2 = p2[1] * Math.PI / 180;
      total += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
    }
    return (total * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2.0;
  }

  function polygonAreaHa(rings) {
    if (!rings || !rings.length) return 0;
    let area = Math.abs(ringSignedAreaM2(rings[0]));
    for (let i = 1; i < rings.length; i++) {
      area -= Math.abs(ringSignedAreaM2(rings[i]));
    }
    return Math.max(0, area) / 10000.0;
  }

  function isClosed(ring) {
    if (!ring || ring.length < 4) return false;
    const a = ring[0], b = ring[ring.length - 1];
    return a[0] === b[0] && a[1] === b[1];
  }

  function normaliseFeatures(obj) {
    if (!obj || typeof obj !== "object") throw new Error("Invalid JSON root.");
    if (obj.type === "FeatureCollection") return obj.features || [];
    if (obj.type === "Feature") return [obj];
    if (["Point", "Polygon", "MultiPolygon"].includes(obj.type)) {
      return [{ type: "Feature", properties: {}, geometry: obj }];
    }
    throw new Error("Unsupported GeoJSON type: " + String(obj.type));
  }

  function checkCoord(pt, issues, label) {
    if (!Array.isArray(pt) || pt.length < 2 || typeof pt[0] !== "number" || typeof pt[1] !== "number") {
      issues.push({ sev: "err", msg: label + ": malformed coordinate pair" });
      return false;
    }
    const [lon, lat] = pt;
    if (lon < -180 || lon > 180 || lat < -90 || lat > 90) {
      issues.push({ sev: "err", msg: label + ": out of WGS84 bounds (" + lon + ", " + lat + ")" });
    }
    if (decimalPlaces(lon) < 6 || decimalPlaces(lat) < 6) {
      issues.push({ sev: "warn", msg: label + ": fewer than 6 decimal places (" + lon + ", " + lat + ")" });
    }
    return true;
  }

  function cleanRing(ring, wantCCW) {
    const out = ring.map(pt => [round6(pt[0]), round6(pt[1])]);
    if (out.length && (out[0][0] !== out[out.length - 1][0] || out[0][1] !== out[out.length - 1][1])) {
      out.push([out[0][0], out[0][1]]);
    }
    const signed = ringSignedAreaM2(out);
    if ((wantCCW && signed < 0) || (!wantCCW && signed > 0)) {
      out.reverse();
    }
    return out;
  }

  function validateGeoJSON(raw) {
    const features = normaliseFeatures(raw);
    const reports = [];
    const cleaned = { type: "FeatureCollection", features: [] };

    features.forEach((f, idx) => {
      const props = f.properties || {};
      const id = props.plot_id || ("Plot #" + (idx + 1));
      const g = f.geometry || {};
      const issues = [];
      let areaHa = Number(props.declared_area_ha || 0);
      let cleanedGeom = g;

      if (g.type === "Point") {
        checkCoord(g.coordinates, issues, id);
        if (areaHa > 4) {
          issues.push({ sev: "err", msg: "Plot >4 ha (" + areaHa.toFixed(2) + " ha) must be submitted as a Polygon, not a Point." });
        }
        cleanedGeom = { type: "Point", coordinates: [round6(g.coordinates[0]), round6(g.coordinates[1])] };
      } else if (g.type === "Polygon") {
        const rings = g.coordinates || [];
        areaHa = polygonAreaHa(rings);
        const newRings = [];
        rings.forEach((ring, ri) => {
          if (!isClosed(ring)) issues.push({ sev: "err", msg: "Ring " + ri + " is not closed (first != last vertex)." });
          if (ring.length < 4) issues.push({ sev: "err", msg: "Ring " + ri + " has fewer than 4 vertices." });
          const signed = ringSignedAreaM2(ring);
          if (ri === 0 && signed < 0) issues.push({ sev: "warn", msg: "Exterior ring is clockwise (RFC 7946 expects CCW)." });
          if (ri > 0 && signed > 0) issues.push({ sev: "warn", msg: "Interior hole ring " + ri + " is CCW (RFC 7946 expects CW)." });
          let lowPrec = 0;
          ring.forEach(pt => {
            if (Array.isArray(pt) && pt.length >= 2) {
              if (pt[0] < -180 || pt[0] > 180 || pt[1] < -90 || pt[1] > 90) {
                issues.push({ sev: "err", msg: "Vertex out of WGS84 bounds." });
              }
              if (decimalPlaces(pt[0]) < 6 || decimalPlaces(pt[1]) < 6) lowPrec++;
            }
          });
          if (lowPrec > 0) issues.push({ sev: "warn", msg: lowPrec + " vertex/vertices in ring " + ri + " have <6 decimals." });
          newRings.push(cleanRing(ring, ri === 0));
        });
        cleanedGeom = { type: "Polygon", coordinates: newRings };
      } else if (g.type === "MultiPolygon") {
        let totalHa = 0;
        const newPolys = [];
        (g.coordinates || []).forEach((poly, pi) => {
          totalHa += polygonAreaHa(poly);
          const newRings = poly.map((ring, ri) => {
            if (!isClosed(ring)) issues.push({ sev: "err", msg: "Poly " + pi + " ring " + ri + " is not closed." });
            return cleanRing(ring, ri === 0);
          });
          newPolys.push(newRings);
        });
        areaHa = totalHa;
        cleanedGeom = { type: "MultiPolygon", coordinates: newPolys };
      } else {
        issues.push({ sev: "err", msg: "Unsupported geometry type: " + String(g.type) });
      }

      const errs = issues.filter(i => i.sev === "err").length;
      const warns = issues.filter(i => i.sev === "warn").length;
      reports.push({ id, type: g.type || "?", areaHa, errs, warns, issues });
      cleaned.features.push({ type: "Feature", properties: props, geometry: cleanedGeom });
    });

    return { reports, cleaned };
  }

  function renderValidation() {
    const rawText = document.getElementById("geojson-input").value.trim();
    const kpiEl = document.getElementById("geo-kpis");
    const resEl = document.getElementById("geo-results");
    if (!rawText) {
      resEl.innerHTML = '<p style="color:var(--muted);">Paste GeoJSON or click a sample fixture above.</p>';
      kpiEl.classList.add("hidden");
      return null;
    }
    let parsed;
    try {
      parsed = JSON.parse(rawText);
    } catch (e) {
      kpiEl.classList.add("hidden");
      resEl.innerHTML = '<p><span class="badge badge-err">JSON Error</span> ' + e.message + "</p>";
      return null;
    }
    let out;
    try {
      out = validateGeoJSON(parsed);
    } catch (e) {
      kpiEl.classList.add("hidden");
      resEl.innerHTML = '<p><span class="badge badge-err">Schema Error</span> ' + e.message + "</p>";
      return null;
    }
    const total = out.reports.length;
    const totalErrs = out.reports.reduce((a, r) => a + r.errs, 0);
    const totalWarns = out.reports.reduce((a, r) => a + r.warns, 0);
    const ready = out.reports.filter(r => r.errs === 0).length;

    kpiEl.classList.remove("hidden");
    kpiEl.innerHTML =
      '<div class="kpi"><div class="label">Plots Checked</div><div class="val">' + total + '</div></div>' +
      '<div class="kpi"><div class="label">Error-Free Plots</div><div class="val">' + ready + '/' + total + '</div></div>' +
      '<div class="kpi"><div class="label">Errors</div><div class="val">' + totalErrs + '</div></div>' +
      '<div class="kpi"><div class="label">Warnings</div><div class="val">' + totalWarns + '</div></div>';

    let rows = out.reports.map(r => {
      const badge = r.errs > 0
        ? '<span class="badge badge-err">Fix Required</span>'
        : (r.warns > 0 ? '<span class="badge badge-warn">Review</span>' : '<span class="badge badge-ok">Ready</span>');
      const detail = r.issues.length
        ? r.issues.map(i => i.msg).join("; ")
        : "WGS84, precision, closure & winding OK.";
      return "<tr><td>" + r.id + "</td><td>" + r.type + "</td><td>" + r.areaHa.toFixed(2) + " ha</td><td>" + badge + "</td><td>" + detail + "</td></tr>";
    }).join("");
    resEl.innerHTML = "<table><thead><tr><th>Plot</th><th>Type</th><th>Area</th><th>Status</th><th>Findings</th></tr></thead><tbody>" + rows + "</tbody></table>";
    window.__lastCleanGeoJSON = out.cleaned;
    return out;
  }

  function evaluateDD() {
    const size = document.getElementById("org-size").value;
    const commodity = document.getElementById("commodity").value;
    const risk = document.getElementById("country-risk").value;
    const role = document.getElementById("downstream").value;

    const deadline = (size === "large" || commodity === "wood")
      ? "30 December 2026 (large/medium operators & timber scope under Reg. 2025/2650)"
      : "30 June 2027 (micro & small enterprises under Reg. 2025/2650)";

    let tier = "Full Due Diligence (Art. 9, 10 & 11)";
    let badgeCls = "badge-warn";
    let checklist = [
      "Collect WGS84 plot coordinates (6 decimals; Polygon if >4 ha).",
      "Complete Art. 10 risk assessment (deforestation-free & country legality).",
      "Apply Art. 11 risk mitigation until risk is negligible before placing on market.",
      "Submit Due Diligence Statement (DDS) to TRACES NT & retain records for 5 years."
    ];

    if (role === "sme_trader") {
      tier = "SME Trader Record-Keeping (Art. 5(3)-(5))";
      badgeCls = "badge-ok";
      checklist = [
        "No new DDS required if already placed on EU market by an upstream operator.",
        "Record supplier & customer details plus upstream DDS reference numbers.",
        "Retain all traceability records for 5 years."
      ];
    } else if (risk === "low") {
      tier = "Simplified Due Diligence Eligible (Art. 13)";
      badgeCls = "badge-ok";
      checklist = [
        "Collect Art. 9 information including WGS84 geolocation coordinates.",
        "Verify absence of circumvention or mixing with Standard/High-risk supply.",
        "Submit DDS in TRACES NT (Art. 10/11 risk assessment waived unless red flags appear).",
        "Retain documentation and DDS references for 5 years."
      ];
    } else if (risk === "high") {
      tier = "Full Due Diligence + Enhanced Scrutiny (High Risk)";
      badgeCls = "badge-err";
      checklist.push("Expect elevated competent-authority inspection checks (~9% operator rate under Art. 16).");
    }

    document.getElementById("dd-output").innerHTML =
      '<div style="margin-top:14px;">' +
      '<p><span class="badge ' + badgeCls + '">' + tier + '</span></p>' +
      '<p><strong>Applicable deadline:</strong> ' + deadline + '</p>' +
      '<ul>' + checklist.map(c => "<li>" + c + "</li>").join("") + '</ul>' +
      '</div>';
  }

  // Expose pure helpers for Node smoke testing
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { ringSignedAreaM2, polygonAreaHa, validateGeoJSON, SAMPLES };
    return;
  }

  document.getElementById("sample-point").addEventListener("click", () => {
    document.getElementById("geojson-input").value = JSON.stringify(SAMPLES.point, null, 2);
    renderValidation();
  });
  document.getElementById("sample-poly").addEventListener("click", () => {
    document.getElementById("geojson-input").value = JSON.stringify(SAMPLES.poly, null, 2);
    renderValidation();
  });
  document.getElementById("sample-flawed").addEventListener("click", () => {
    document.getElementById("geojson-input").value = JSON.stringify(SAMPLES.flawed, null, 2);
    renderValidation();
  });
  document.getElementById("geojson-file").addEventListener("change", (ev) => {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      document.getElementById("geojson-input").value = String(reader.result || "");
      renderValidation();
    };
    reader.readAsText(file);
  });
  document.getElementById("btn-validate").addEventListener("click", renderValidation);
  document.getElementById("btn-clean-export").addEventListener("click", () => {
    const out = renderValidation();
    if (!out) return;
    const blob = new Blob([JSON.stringify(out.cleaned, null, 2)], { type: "application/geo+json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "eudr_cleaned_plots.geojson";
    a.click();
    URL.revokeObjectURL(a.href);
  });
  document.getElementById("btn-check-dd").addEventListener("click", evaluateDD);

  // Initial render
  document.getElementById("geojson-input").value = JSON.stringify(SAMPLES.poly, null, 2);
  renderValidation();
  evaluateDD();
})();
