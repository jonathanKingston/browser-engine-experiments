(function () {
  var params = new URLSearchParams(location.search);
  var run = params.get("__run") || "";
  var probe = params.get("__probe") === "1";
  function post(kind, obj) {
    obj = obj || {};
    obj.run = run;
    obj.t = performance.now();
    try {
      var x = new XMLHttpRequest();
      x.open("POST", "/__" + kind, false);
      x.send(JSON.stringify(obj));
    } catch (e) {}
  }
  window.__post = post;
  window.__done = function (data) { post("done", { data: data }); };
  if (location.pathname.indexOf("/PerformanceTests/") >= 0) {
    // WebKit's runner.js collects lines and calls notifyDone() at the end.
    window.testRunner = {
      waitUntilDone: function () {},
      dumpAsText: function () {},
      notifyDone: function () {
        var log = document.getElementById("log");
        post("done", { data: { log: log ? log.textContent : "" } });
      }
    };
  }
  if (location.pathname.indexOf("/speedometer/") >= 0) {
    window.addEventListener("SpeedometerDone", function () {
      var metrics = (window.benchmarkClient && window.benchmarkClient._metrics) || {};
      var out = {};
      Object.keys(metrics).forEach(function (k) {
        var m = metrics[k];
        if (k.split("/").length <= 2) out[k] = { mean: m.mean, unit: m.unit };
      });
      post("done", { data: out });
    });
  }
  var origLog = console.log;
  console.log = function () {
    var msg = Array.prototype.map.call(arguments, function (a) {
      return typeof a === "object" ? JSON.stringify(a) : String(a);
    }).join(" ");
    post("log", { msg: msg });
    return origLog.apply(console, arguments);
  };
  window.addEventListener("error", function (e) {
    post("log", { msg: "ERROR " + e.message + " @" + e.filename + ":" + e.lineno });
  });
  function median(a) {
    a = a.slice().sort(function (x, y) { return x - y; });
    return a[a.length >> 1];
  }
  window.__median = median;
  function timing() {
    var r = {};
    var nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
    var keys = ["responseStart", "responseEnd", "domInteractive", "domContentLoadedEventEnd",
                "loadEventStart", "loadEventEnd"];
    if (nav) {
      keys.forEach(function (k) { r[k] = nav[k]; });
    } else if (performance.timing) {
      var t0 = performance.timing.navigationStart;
      keys.forEach(function (k) { r[k] = performance.timing[k] ? performance.timing[k] - t0 : 0; });
    }
    var paints = performance.getEntriesByType ? performance.getEntriesByType("paint") : [];
    paints.forEach(function (p) { r[p.name] = p.startTime; });
    r.elements = document.getElementsByTagName("*").length;
    r.height = document.documentElement.scrollHeight;
    return r;
  }
  function timeIt(n, fn) {
    var t = [];
    for (var i = 0; i < n; i++) {
      var s = performance.now();
      fn(i);
      t.push(performance.now() - s);
    }
    t.shift();
    return median(t);
  }
  function runProbes() {
    var root = document.documentElement;
    var res = {};
    var sink = 0;
    res.noop_layout = timeIt(7, function () { sink += root.offsetHeight; });
    res.relayout = timeIt(7, function (i) {
      root.style.width = (i % 2 ? 900 : 1000) + "px";
      sink += root.offsetHeight;
    });
    root.style.width = "";
    sink += root.offsetHeight;
    res.restyle_font = timeIt(7, function (i) {
      root.style.fontSize = i % 2 ? "15px" : "16px";
      sink += root.offsetHeight;
    });
    root.style.fontSize = "";
    sink += root.offsetHeight;
    var all = document.body ? document.body.getElementsByTagName("*") : [];
    var last = all.length ? all[all.length - 1] : root;
    res.restyle_color = timeIt(7, function (i) {
      root.style.color = i % 2 ? "rgb(1, 2, 3)" : "rgb(4, 5, 6)";
      sink += getComputedStyle(last).color.length;
    });
    root.style.color = "";
    res.class_toggle = timeIt(7, function (i) {
      root.classList.toggle("__perf_probe", i % 2 == 0);
      sink += root.offsetHeight;
    });
    root.classList.remove("__perf_probe");
    res.qsa = timeIt(7, function () { sink += document.querySelectorAll("*").length; });
    res.hit = timeIt(5, function () {
      for (var y = 10; y < 760; y += 75)
        for (var x = 10; x < 1000; x += 100)
          if (document.elementFromPoint(x, y)) sink++;
    });
    res.rects = timeIt(5, function () {
      for (var i = 0; i < all.length; i += 13) sink += all[i].getBoundingClientRect().top;
    });
    res.sink = sink;
    var frames = [], y = 0, prev = performance.now(), n = 0;
    var max = Math.max(0, root.scrollHeight - innerHeight);
    function step() {
      var now = performance.now();
      frames.push(now - prev);
      prev = now;
      y = Math.min(max, y + 400);
      window.scrollTo(0, y);
      if (++n < 40) {
        requestAnimationFrame(step);
      } else {
        frames.shift();
        res.scroll_frame_median = median(frames);
        res.scroll_frame_max = Math.max.apply(null, frames);
        res.scroll_frames = frames.map(function (f) { return Math.round(f * 10) / 10; });
        post("probe", res);
      }
    }
    requestAnimationFrame(step);
  }
  window.addEventListener("load", function () {
    setTimeout(function () {
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          var r = timing();
          r.frame = performance.now();
          post("load", r);
          if (probe) setTimeout(runProbes, 100);
        });
      });
    }, 0);
  });
})();
