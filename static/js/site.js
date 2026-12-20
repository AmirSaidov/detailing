(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const desktop = window.matchMedia("(hover: hover) and (pointer: fine) and (min-width: 1024px)").matches;
  const hasGsap = Boolean(window.gsap && window.ScrollTrigger) && !reduce;
  const root = document.documentElement;
  if (!hasGsap) root.classList.add("no-gsap");

  const header = document.querySelector("[data-header]");
  function onScroll() {
    header.classList.toggle("is-scrolled", window.scrollY > 20);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  initBooking();

  const preloader = document.querySelector("[data-preloader]");
  function start() {
    preloader.classList.add("is-done");
    if (hasGsap) animate();
    if (document.querySelector("[data-booked]")) {
      document.getElementById("booking").scrollIntoView({ behavior: reduce ? "auto" : "smooth" });
      if (!reduce) confetti();
    }
  }
  if (document.readyState === "complete") setTimeout(start, 300);
  else window.addEventListener("load", () => setTimeout(start, 300));

  function animate() {
    gsap.registerPlugin(ScrollTrigger);

    gsap.from(".hero__line", { yPercent: 110, duration: 1.1, ease: "power4.out", stagger: 0.15 });
    gsap.from([".hero__eyebrow", ".hero__text", ".hero__actions"], { y: 24, opacity: 0, duration: 0.8, delay: 0.5, stagger: 0.12 });

    const track = document.querySelector("[data-marquee]");
    const loop = gsap.to(track, { xPercent: -50, duration: 30, ease: "none", repeat: -1 });
    let speed = 1;
    ScrollTrigger.create({
      onUpdate(self) {
        speed = 1 + Math.min(Math.abs(self.getVelocity()) / 300, 6);
        loop.timeScale(self.direction < 0 ? -speed : speed);
      },
    });
    gsap.ticker.add(() => {
      const ts = loop.timeScale();
      const target = ts < 0 ? -1 : 1;
      loop.timeScale(ts + (target - ts) * 0.05);
    });

    document.querySelectorAll("[data-split]").forEach((title) => {
      const text = title.textContent;
      title.setAttribute("aria-label", text);
      title.innerHTML = "";
      text.split(" ").forEach((word, wi, words) => {
        const w = document.createElement("span");
        w.style.display = "inline-block";
        w.setAttribute("aria-hidden", "true");
        [...word].forEach((ch) => {
          const c = document.createElement("span");
          c.className = "char";
          c.textContent = ch;
          w.appendChild(c);
        });
        title.appendChild(w);
        if (wi < words.length - 1) title.appendChild(document.createTextNode(" "));
      });
      gsap.from(title.querySelectorAll(".char"), {
        yPercent: 100,
        opacity: 0,
        duration: 0.6,
        ease: "power3.out",
        stagger: 0.03,
        scrollTrigger: { trigger: title, start: "top 85%" },
      });
    });

    gsap.utils.toArray("[data-stagger]").forEach((card, i) => {
      gsap.from(card, {
        y: 60,
        opacity: 0,
        duration: 0.8,
        delay: (i % 4) * 0.1,
        ease: "power3.out",
        scrollTrigger: { trigger: card, start: "top 90%" },
      });
    });

    gsap.from(".booking__card", { y: 40, opacity: 0, duration: 0.9, ease: "power3.out", scrollTrigger: { trigger: ".booking__card", start: "top 85%" } });

    if (desktop) initCursor();
  }

  function initCursor() {
    const cursor = document.querySelector("[data-cursor]");
    document.body.classList.add("has-cursor");
    const xTo = gsap.quickTo(cursor, "x", { duration: 0.2, ease: "power3" });
    const yTo = gsap.quickTo(cursor, "y", { duration: 0.2, ease: "power3" });
    window.addEventListener("mousemove", (e) => {
      xTo(e.clientX);
      yTo(e.clientY);
    });
    document.querySelectorAll("a, button, label, input, select").forEach((el) => {
      el.addEventListener("mouseenter", () => cursor.classList.add("is-hover"));
      el.addEventListener("mouseleave", () => cursor.classList.remove("is-hover"));
    });
    document.querySelectorAll(".magnetic").forEach((btn) => {
      btn.addEventListener("mousemove", (e) => {
        const r = btn.getBoundingClientRect();
        gsap.to(btn, { x: (e.clientX - r.left - r.width / 2) * 0.3, y: (e.clientY - r.top - r.height / 2) * 0.4, duration: 0.3 });
      });
      btn.addEventListener("mouseleave", () => gsap.to(btn, { x: 0, y: 0, duration: 0.5, ease: "elastic.out(1, .4)" }));
    });
  }

  function initBooking() {
    const form = document.querySelector("[data-booking]");
    if (!form) return;
    const service = form.querySelector("[data-service]");
    const slotsBox = form.querySelector("[data-slots]");
    const timeInput = form.querySelector("[data-time]");
    const submit = form.querySelector("[data-submit]");
    const url = form.dataset.slotsUrl;
    let request = 0;

    function selectedDate() {
      const checked = form.querySelector("input[name=date]:checked");
      return checked ? checked.value : "";
    }

    function syncSubmit() {
      submit.disabled = !timeInput.value;
    }

    async function loadSlots() {
      const id = ++request;
      slotsBox.innerHTML = '<span class="muted">Загружаем свободное время…</span>';
      const params = new URLSearchParams({ service: service.value, date: selectedDate() });
      let data = { slots: [] };
      try {
        const res = await fetch(url + "?" + params);
        data = await res.json();
      } catch (e) {
        slotsBox.innerHTML = '<span class="muted">Не удалось загрузить время. Обновите страницу.</span>';
        return;
      }
      if (id !== request) return;
      slotsBox.innerHTML = "";
      const free = data.slots.filter((s) => s.free);
      if (!free.length) {
        slotsBox.innerHTML = '<span class="muted">На этот день свободного времени нет, выберите другой.</span>';
        timeInput.value = "";
        syncSubmit();
        return;
      }
      if (!free.some((s) => s.time === timeInput.value)) timeInput.value = "";
      data.slots.forEach((s) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "slot" + (s.time === timeInput.value ? " is-active" : "");
        b.textContent = s.time;
        b.disabled = !s.free;
        b.title = s.free ? "Свободно" : "Занято";
        b.addEventListener("click", () => {
          slotsBox.querySelectorAll(".slot").forEach((x) => x.classList.remove("is-active"));
          b.classList.add("is-active");
          timeInput.value = s.time;
          syncSubmit();
        });
        slotsBox.appendChild(b);
      });
      syncSubmit();
    }

    service.addEventListener("change", loadSlots);
    form.querySelectorAll("input[name=date]").forEach((r) => r.addEventListener("change", loadSlots));
    document.querySelectorAll("[data-pick-service]").forEach((link) =>
      link.addEventListener("click", () => {
        service.value = link.dataset.pickService;
        loadSlots();
      })
    );
    form.addEventListener("submit", (e) => {
      if (!timeInput.value) e.preventDefault();
      else submit.disabled = true;
    });
    loadSlots();
  }

  function confetti() {
    const canvas = document.querySelector("[data-confetti]");
    const ctx = canvas.getContext("2d");
    const dpr = window.devicePixelRatio || 1;
    canvas.width = innerWidth * dpr;
    canvas.height = innerHeight * dpr;
    ctx.scale(dpr, dpr);
    const colors = ["#81D8D0", "#E9EAEC", "#5B8DEF", "#F5A623", "#3DDC84"];
    const pieces = Array.from({ length: 160 }, () => ({
      x: innerWidth / 2,
      y: innerHeight * 0.45,
      vx: (Math.random() - 0.5) * 16,
      vy: Math.random() * -16 - 4,
      size: Math.random() * 7 + 4,
      rot: Math.random() * Math.PI,
      vr: (Math.random() - 0.5) * 0.3,
      color: colors[Math.floor(Math.random() * colors.length)],
    }));
    let frame = 0;
    function tick() {
      ctx.clearRect(0, 0, innerWidth, innerHeight);
      pieces.forEach((p) => {
        p.vy += 0.35;
        p.vx *= 0.99;
        p.x += p.vx;
        p.y += p.vy;
        p.rot += p.vr;
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
        ctx.restore();
      });
      frame += 1;
      if (frame < 220) requestAnimationFrame(tick);
      else ctx.clearRect(0, 0, innerWidth, innerHeight);
    }
    tick();
  }
})();
