(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (!('IntersectionObserver' in window) || !Element.prototype.animate) return;

  const running = new Set();
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry, index) => {
      if (!entry.isIntersecting) return;
      observer.unobserve(entry.target);
      if (reducedMotion.matches) return;
      const animation = entry.target.animate([
        { opacity: 0, transform: 'translateY(24px)' },
        { opacity: 1, transform: 'translateY(0)' }
      ], {
        duration: 600,
        delay: Math.min(index % 4 * 70, 210),
        easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)',
        fill: 'backwards'
      });
      running.add(animation);
      const release = () => running.delete(animation);
      animation.addEventListener('finish', release, { once: true });
      animation.addEventListener('cancel', release, { once: true });
    });
  }, { threshold: 0.08 });

  // Content stays visible without JavaScript or if motion is disabled.
  document.querySelectorAll(
    '.card-grid > .card, .use-case-grid .about-card, ' +
    '.category-layout, .contact-card, .cta, .order-steps .step, .faq details'
  ).forEach((element) => observer.observe(element));

  reducedMotion.addEventListener('change', () => {
    if (reducedMotion.matches) {
      running.forEach((animation) => animation.cancel());
      running.clear();
    }
  });
})();
