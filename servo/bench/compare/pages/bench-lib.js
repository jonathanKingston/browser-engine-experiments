// Shared helpers for the mb-*.html microbenchmarks. Results go to console.log
// (Servo prints it) and to the perfrun harness when present.
(function () {
  var results = {};
  var sink = 0;
  var params = new URLSearchParams(location.search);
  function median(t) {
    t = t.slice().sort(function (a, b) { return a - b; });
    return t[t.length >> 1];
  }
  function round(x) { return Math.round(x * 1000) / 1000; }
  window.B = {
    results: results,
    param: function (name, fallback) { var v = params.get(name); return v === null ? fallback : v; },
    flush: function () { sink += document.documentElement.offsetHeight; return sink; },
    use: function (x) { sink += +x || 0; },
    measure: function (name, n, fn, setup) {
      // Some browsers round performance.now() to whole milliseconds. Group
      // short operations, keeping setup (such as repopulating a tree) untimed.
      var repeats = Math.min(64, Math.max(1, parseInt(params.get("repeat_" + name), 10) || 1));
      var t = [], step = 0;
      for (var i = 0; i < n; i++) {
        var elapsed = 0;
        if (setup) {
          for (var j = 0; j < repeats; j++) {
            setup(step);
            var s = performance.now();
            fn(step++);
            elapsed += performance.now() - s;
          }
        } else {
          var start = performance.now();
          for (var k = 0; k < repeats; k++) fn(step++);
          elapsed = performance.now() - start;
        }
        t.push(elapsed / repeats);
      }
      results[name + "_first"] = round(t.shift());
      results[name] = round(median(t));
    },
    once: function (name, fn) {
      var s = performance.now();
      fn();
      results[name] = round(performance.now() - s);
    },
    frames: function (name, n, fn) {
      return new Promise(function (resolve) {
        var t = [], prev = 0, i = 0;
        function step(ts) {
          var now = performance.now();
          if (i > 0) t.push(now - prev);
          prev = now;
          if (i++ >= n) {
            t.sort(function (a, b) { return a - b; });
            results[name + "_median"] = round(t[t.length >> 1]);
            results[name + "_p90"] = round(t[Math.floor(t.length * 0.9)]);
            results[name + "_fps"] = round(1000 * t.length / t.reduce(function (a, b) { return a + b; }, 0));
            resolve();
            return;
          }
          fn(i);
          requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    },
    finish: function () {
      results.sink = sink % 1000;
      console.log("MB " + JSON.stringify(results));
      if (window.__done) window.__done(results);
    },
    text: function (seed, words) {
      var vocab = ["layout", "engine", "servo", "style", "patch", "block", "inline", "grid", "flex",
        "counter", "anchor", "paint", "frame", "query", "table", "box", "line", "text", "font", "node"];
      var out = [], x = seed * 2654435761 >>> 0;
      for (var i = 0; i < words; i++) {
        x = (x * 1103515245 + 12345) >>> 0;
        out.push(vocab[(x >>> 16) % vocab.length]);
      }
      return out.join(" ");
    },
    later: function (fn) { window.addEventListener("load", function () { setTimeout(fn, 50); }); }
  };
})();
