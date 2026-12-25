// Scroll down as a reader would, so that sticky headers, lazy pictures and scroll handlers act.
window.scrollTo(0, 1500);
return {scrolled: Math.round(window.scrollY)};
