// The dark mode button. It works in the browser only, without asking Python,
// so the change is instant and nothing on the page is loaded again.

const page = document.documentElement;

function setTheme(theme) {
  page.dataset.theme = theme; // style.css changes all colors with this value.
  try {
    localStorage.setItem("dentamate-theme", theme); // Remember it for next time.
  } catch (error) {
    // Some private windows do not allow saving. The button still works.
  }
}

function startTheme() {
  let savedTheme = null;
  try {
    savedTheme = localStorage.getItem("dentamate-theme");
  } catch (error) {
    // Nothing saved: start with the light theme.
  }
  setTheme(savedTheme === "dark" ? "dark" : "light");
}

async function changeTheme(button) {
  const nextTheme = page.dataset.theme === "dark" ? "light" : "dark";
  const noMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!document.startViewTransition || noMotion) {
    setTheme(nextTheme);
    return;
  }

  // The browser takes a picture of the old page, then we show the new page
  // inside a circle that grows from the button to the farthest corner.
  const box = button.getBoundingClientRect();
  const x = box.left + box.width / 2;
  const y = box.top + box.height / 2;
  const radius = Math.hypot(
    Math.max(x, innerWidth - x),
    Math.max(y, innerHeight - y)
  );
  const change = document.startViewTransition(() => setTheme(nextTheme));
  await change.ready;
  page.animate(
    {
      clipPath: [
        `circle(0px at ${x}px ${y}px)`,
        `circle(${radius}px at ${x}px ${y}px)`,
      ],
    },
    {
      duration: 850,
      easing: "cubic-bezier(0.6, 0, 0.2, 1)",
      pseudoElement: "::view-transition-new(root)",
    }
  );
}

// Streamlit can replace the button with a new one, for example when the language
// changes. So we listen to the whole page, and only once.
if (!window.dentamateThemeIsReady) {
  window.dentamateThemeIsReady = true;
  startTheme();
  document.addEventListener("click", (event) => {
    const button = event.target.closest("#dm-theme");
    if (button) changeTheme(button);
  });

  // Tell screen readers which language to speak. app.py adds a hidden "dm-ar"
  // element on the Arabic site, so we check again when the page changes.
  const updateLanguage = () => {
    page.lang = document.querySelector(".dm-ar") ? "ar" : "en";
  };
  updateLanguage();
  new MutationObserver(updateLanguage).observe(document.body, {
    childList: true,
    subtree: true,
  });
}
