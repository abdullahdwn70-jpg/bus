(function () {
  "use strict";

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function formatNumber(value, decimals) {
    return value.toLocaleString(undefined, {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
  }

  function countTo(el, target, options) {
    options = options || {};
    const prefix = options.prefix || "";
    const decimals = options.dec || 0;
    const duration = options.dur || 900;
    const startValue = parseFloat(el.dataset.current || "0");

    if (reduce || startValue === target) {
      el.textContent = prefix + formatNumber(target, decimals);
      el.dataset.current = target;
      return;
    }

    const startTime = performance.now();
    function frame(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = prefix + formatNumber(startValue + (target - startValue) * eased, decimals);
      if (progress < 1) requestAnimationFrame(frame);
      else el.dataset.current = target;
    }
    requestAnimationFrame(frame);
  }

  window.BusGo = { countTo };

  document.addEventListener("DOMContentLoaded", function () {
    const nav = document.querySelector(".premium-nav");
    const updateNav = () => nav?.classList.toggle("is-scrolled", window.scrollY > 24);
    updateNav();
    window.addEventListener("scroll", updateNav, { passive: true });

    const revealElements = document.querySelectorAll(".reveal");
    if (reduce || !("IntersectionObserver" in window)) {
      revealElements.forEach(el => el.classList.add("revealed"));
    } else {
      const revealObserver = new IntersectionObserver(entries => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            entry.target.classList.add("revealed");
            revealObserver.unobserve(entry.target);
          }
        });
      }, { threshold: 0.12 });
      revealElements.forEach(el => revealObserver.observe(el));
    }

    document.querySelectorAll(".anim-fade-up, .anim-scale").forEach(el => el.classList.add("in"));

    document.querySelectorAll("[data-count]").forEach(el => {
      const target = parseFloat(el.dataset.count);
      const options = { prefix: el.dataset.prefix || "", dec: parseInt(el.dataset.dec || "0", 10) };
      el.dataset.current = "0";
      el.textContent = options.prefix + formatNumber(0, options.dec);
      if (reduce || !("IntersectionObserver" in window)) {
        countTo(el, target, options);
      } else {
        const observer = new IntersectionObserver(entries => {
          if (entries[0].isIntersecting) {
            countTo(el, target, options);
            observer.disconnect();
          }
        }, { threshold: 0.5 });
        observer.observe(el);
      }
    });

    document.querySelectorAll(".counter").forEach(counter => {
      const target = Number(counter.dataset.target || 0);
      if (reduce || !("IntersectionObserver" in window)) {
        counter.textContent = target;
      } else {
        const observer = new IntersectionObserver(entries => {
          if (entries[0].isIntersecting) {
            countTo(counter, target, { dur: 1400 });
            observer.disconnect();
          }
        }, { threshold: 0.5 });
        observer.observe(counter);
      }
    });
  });
})();
