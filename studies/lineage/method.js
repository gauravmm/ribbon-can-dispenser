const carousel = document.querySelector("#test-carousel");
const strip = carousel.querySelector(".test-strip");
const slides = Array.from(strip.children);
const label = carousel.querySelector("span");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
let slide = 0;

function showSlide(next) {
  slide = (next + slides.length) % slides.length;
  strip.scrollTo({
    left: slide * strip.clientWidth,
    behavior: reducedMotion.matches ? "instant" : "smooth",
  });
}

carousel.querySelectorAll("button").forEach((button, i) => {
  button.addEventListener("click", () => showSlide(slide + (i ? 1 : -1)));
});
strip.addEventListener("keydown", event => {
  if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
  event.preventDefault();
  showSlide(slide + (event.key === "ArrowRight" ? 1 : -1));
});
strip.addEventListener("scrollend", () => {
  slide = Math.round(strip.scrollLeft / strip.clientWidth);
});
strip.addEventListener("scroll", () => {
  const current = Math.round(strip.scrollLeft / strip.clientWidth);
  const caption = slides[current]?.dataset.caption;
  const text = (current + 1) + " / " + slides.length + " · " + caption;
  if (caption && label.textContent !== text) label.textContent = text;
});

const plot = document.querySelector(".results-plot");
const score = document.querySelector("#score-label");
const finalScore = score.textContent;
for (const point of plot.querySelectorAll("a")) {
  const show = () => { score.textContent = point.dataset.score; };
  point.addEventListener("pointerenter", show);
  point.addEventListener("focus", show);
}
plot.addEventListener("pointerleave", () => { score.textContent = finalScore; });
plot.addEventListener("focusout", () => { score.textContent = finalScore; });
