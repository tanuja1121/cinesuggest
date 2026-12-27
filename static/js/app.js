"use strict";

// Shared page helpers.
const $ = (id) => document.getElementById(id);
const page = document.body.dataset.page;
const csrf = document.querySelector('meta[name="csrf-token"]').content;
let toastTimer,
  refreshMovies = null;
let language = new URLSearchParams(location.search).get("language") || "";

function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    $("toast").hidden = true;
  }, 3200);
}
async function fetchJSON(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = "Something went wrong. Please try again.";
    try {
      message = (await response.json()).error || message;
    } catch (_) {}
    throw new Error(message);
  }
  return response.json();
}
function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

// Mobile navigation.
$("nav-toggle").addEventListener("click", () => {
  const open = $("nav-links").classList.toggle("open");
  $("nav-toggle").setAttribute("aria-expanded", String(open));
  $("nav-toggle").textContent = open ? "✕" : "☰";
});
$("nav-links").addEventListener("click", (event) => {
  if (event.target.closest("a")) {
    $("nav-links").classList.remove("open");
    $("nav-toggle").setAttribute("aria-expanded", "false");
    $("nav-toggle").textContent = "☰";
  }
});

// Cookie preference. No analytics/tracking cookies are installed.
const cookiePanel = $("cookie-panel");
let cookieChoice = null;
try {
  cookieChoice = localStorage.getItem("cinesuggest-cookie-choice");
} catch (_) {}
cookiePanel.hidden = Boolean(cookieChoice);
function saveCookieChoice(choice) {
  try {
    localStorage.setItem("cinesuggest-cookie-choice", choice);
  } catch (_) {}
  cookiePanel.hidden = true;
}
$("cookie-accept").addEventListener("click", () =>
  saveCookieChoice("accepted"),
);
$("cookie-decline").addEventListener("click", () =>
  saveCookieChoice("essential"),
);
$("cookie-settings").addEventListener("click", () => {
  cookiePanel.hidden = false;
  $("cookie-decline").focus();
});

// Fall back to a readable title tile if a cached or remote image fails.
function imageFallback(img) {
  function handleError() {
    const fallback = img.dataset.fallback;
    if (fallback && !img.dataset.retry && img.src !== fallback) {
      img.dataset.retry = "1";
      img.src = fallback;
    } else img.hidden = true;
  }
  img.addEventListener("error", handleError);
  if (img.complete && img.naturalWidth === 0) handleError();
}
document
  .querySelectorAll(".poster img, .detail-poster img")
  .forEach(imageFallback);

// Favorites.
function setFavorite(button, saved) {
  button.classList.toggle("saved", saved);
  button.setAttribute("aria-pressed", String(saved));
  if (button.dataset.detail === "1") {
    button.textContent = saved ? "♥ Saved to favorites" : "♡ Add to favorites";
  } else {
    const title =
      button.dataset.title ||
      button.closest(".movie-card")?.querySelector("h3")?.textContent ||
      "movie";
    button.setAttribute(
      "aria-label",
      (saved ? "Remove from" : "Add to") + " favorites: " + title,
    );
    button.textContent = saved ? "♥" : "♡";
  }
}
document.addEventListener("click", async (event) => {
  const btn = event.target.closest("[data-favorite]");
  if (!btn || btn.disabled) return;
  const matches = [...document.querySelectorAll("[data-favorite]")].filter(
    (b) => b.dataset.favorite === btn.dataset.favorite,
  );
  matches.forEach((b) => {
    b.disabled = true;
  });
  try {
    const data = await fetchJSON(
      "/api/favorites/" + encodeURIComponent(btn.dataset.favorite),
      { method: "POST", headers: { "X-CSRF-Token": csrf } },
    );
    matches.forEach((b) => setFavorite(b, data.saved));
    $("fav-count").textContent = data.count;
    toast(data.saved ? "Added to favorites" : "Removed from favorites");
    if (["favorites", "for-you"].includes(page) && refreshMovies)
      refreshMovies();
  } catch (error) {
    toast(error.message);
  } finally {
    matches.forEach((b) => {
      b.disabled = false;
    });
  }
});

// Personal star ratings on the film details page.
const ratingPanel = $("personal-rating");
if (ratingPanel) {
  const stars = [...ratingPanel.querySelectorAll(".star-button")];
  function paint(value) {
    stars.forEach((b) => {
      const n = Number(b.dataset.stars);
      b.classList.toggle("filled", n <= value);
      b.setAttribute("aria-pressed", String(n === value));
    });
    $("rating-label").textContent = value ? value + " / 5" : "Not rated yet";
    $("clear-rating").disabled = !value;
  }
  async function saveRating(value) {
    stars.forEach((b) => {
      b.disabled = true;
    });
    $("clear-rating").disabled = true;
    try {
      const data = await fetchJSON(
        "/api/ratings/" + encodeURIComponent(ratingPanel.dataset.movie),
        {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
          body: JSON.stringify({ stars: value }),
        },
      );
      ratingPanel.dataset.initial = String(data.stars);
      toast(
        data.stars
          ? "Rating saved! Your For You picks are updated."
          : "Rating cleared.",
      );
    } catch (error) {
      toast(error.message);
    } finally {
      stars.forEach((b) => {
        b.disabled = false;
      });
      paint(Number(ratingPanel.dataset.initial));
    }
  }
  stars.forEach((b) =>
    b.addEventListener("click", () => saveRating(Number(b.dataset.stars))),
  );
  $("clear-rating").addEventListener("click", () => saveRating(0));
  paint(Number(ratingPanel.dataset.initial));
}

function filterParams() {
  const params = new URLSearchParams();
  if (language) params.set("language", language);
  for (const key of ["genre", "rating", "mood"])
    if ($(key)?.value) params.set(key, $(key).value);
  return params;
}

// Filter-aware random movie.
document.querySelectorAll(".random-button").forEach((button) => {
  button.addEventListener("click", async () => {
    button.disabled = true;
    const original = button.textContent;
    button.textContent = "Finding a movie…";
    try {
      const data = await fetchJSON("/api/random?" + filterParams());
      location.href = "/movie/" + encodeURIComponent(data.movie.id);
    } catch (error) {
      toast(error.message);
      button.disabled = false;
      button.textContent = original;
    }
  });
});

// Construct movie cards without inserting untrusted HTML.
function movieCard(movie, savedIds, ratings) {
  const card = node("article", "movie-card glass");
  const url = "/movie/" + encodeURIComponent(movie.id);
  const poster = node("a", "poster");
  poster.href = url;
  poster.setAttribute("aria-label", "View " + movie.title);
  poster.append(node("span", "poster-fallback", movie.title));
  if (movie.poster_url) {
    const img = node("img");
    img.alt = movie.title + " poster";
    img.loading = "lazy";
    img.decoding = "async";
    img.dataset.fallback = movie.poster_fallback_url || "";
    img.src = movie.poster_url;
    poster.append(img);
    imageFallback(img);
  }
  if (movie.rating !== null && movie.rating !== undefined) {
    const rating = node("span", "rating-badge");
    const star = node("span", "", "★");
    star.setAttribute("aria-hidden", "true");
    rating.append(
      star,
      document.createTextNode(Number(movie.rating).toFixed(1)),
    );
    rating.title = "IMDb rating (snapshot)";
    poster.append(rating);
  }
  const favorite = node("button", "favorite-button");
  favorite.type = "button";
  favorite.dataset.favorite = movie.id;
  favorite.dataset.title = movie.title;
  setFavorite(favorite, savedIds.includes(movie.id));
  const content = node("div", "card-content");
  const meta = node("div", "card-meta");
  meta.append(
    node("span", "language-badge", movie.language),
    node("span", "", String(movie.year)),
    node("span", "meta-dot"),
    node("span", "", movie.genres[0]),
  );
  const heading = node("h3");
  const title = node("a", "", movie.title);
  title.href = url;
  heading.append(title);
  content.append(meta, heading);
  if (movie.similarity !== undefined)
    content.append(
      node("span", "match-badge", "✦ " + movie.similarity + "% similarity"),
    );
  content.append(node("p", "", movie.description));
  if (movie.reason) content.append(node("div", "reason-text", movie.reason));
  const details = node("a", "button card-button", "View details");
  details.href = url;
  if (ratings[movie.id])
    details.append(node("small", "", "Rated " + ratings[movie.id] + "★"));
  const arrow = node("span", "", "→");
  arrow.setAttribute("aria-hidden", "true");
  details.append(arrow);
  content.append(details);
  card.append(poster, favorite, content);
  return card;
}

// Search, genre/language/mood filters, sorting and pagination.
if ($("filters")) {
  const query = $("query"),
    genre = $("genre"),
    rating = $("rating"),
    sort = $("sort"),
    mood = $("mood");
  const initial = new URLSearchParams(location.search);
  query.value = initial.get("q") || "";
  if ([...genre.options].some((o) => o.value === initial.get("genre")))
    genre.value = initial.get("genre");
  if (!["Hindi", "Marathi", "English"].includes(language)) language = "";
  let activeRequest,
    debounce,
    offset = 0,
    pending = false;

  function updateChips() {
    document.querySelectorAll("#genre-chips .chip").forEach((chip) => {
      const active = chip.dataset.genre === genre.value;
      chip.classList.toggle("active", active);
      chip.setAttribute("aria-pressed", String(active));
    });
    document.querySelectorAll(".lang-tab").forEach((tab) => {
      const active = tab.dataset.language === language;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-pressed", String(active));
    });
  }
  function renderGrid(target, movies, data, append = false) {
    const cards = movies.map((movie) =>
      movieCard(movie, data.favorite_ids, data.user_ratings),
    );
    if (append) target.append(...cards);
    else target.replaceChildren(...cards);
  }
  async function loadMovies(append = false) {
    if (activeRequest) activeRequest.abort();
    const controller = new AbortController();
    activeRequest = controller;
    pending = true;
    updateChips();
    if (!append) {
      offset = 0;
      $("loading").hidden = false;
      $("empty").hidden = true;
      $("movie-grid").hidden = true;
      $("suggested-section").hidden = true;
    }
    $("load-more").disabled = true;
    $("load-more-area").hidden = true;
    const params = filterParams();
    if (query.value.trim()) params.set("q", query.value.trim());
    params.set("sort", sort.value);
    params.set("offset", offset);
    if (page === "favorites") params.set("favorites", "1");
    if (page === "for-you") params.set("personal", "1");
    if (page === "home" && sort.value === "popular")
      params.set("balanced", "1");
    $("results-title").textContent = query.value.trim()
      ? "Search results"
      : page === "favorites"
        ? "Saved movies"
        : page === "for-you"
          ? "Personalized picks"
          : language
            ? language + " movies"
            : genre.value
              ? genre.value + " movies"
              : "Popular picks";
    try {
      const data = await fetchJSON("/api/movies?" + params, {
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      renderGrid($("movie-grid"), data.movies, data, append);
      $("movie-grid").hidden = false;
      offset += data.movies.length;
      $("results-count").textContent = offset + " of " + data.total + " movies";
      $("empty").hidden = Boolean(data.total);
      $("empty-message").textContent =
        page === "favorites"
          ? "Save a movie with its heart icon, or clear your filters."
          : "Try another title, language, genre or rating.";
      $("load-more-area").hidden = !data.has_more;
      if (!append && data.suggestions.length) {
        $("suggestion-heading").textContent =
          "More like " + data.movies[0].title;
        renderGrid($("suggested-grid"), data.suggestions, data);
        $("suggested-section").hidden = false;
      }
      if ($("personal-message"))
        $("personal-message").textContent = data.personalized
          ? "Ranked using your ratings and favorites. Already rated or saved films are excluded."
          : "Start by rating a movie or saving a favorite. These popular films are a starting point.";
    } catch (error) {
      if (error.name !== "AbortError") {
        if (!append) {
          $("empty").hidden = false;
          $("empty-message").textContent =
            "Unable to load movies. Check the server connection and try again.";
          $("results-count").textContent = "";
        } else toast(error.message);
      }
    } finally {
      if (!controller.signal.aborted) {
        $("loading").hidden = true;
        $("load-more").disabled = false;
        pending = false;
      }
    }
  }
  refreshMovies = () => loadMovies();
  function reset() {
    clearTimeout(debounce);
    query.value = "";
    genre.value = "";
    mood.value = "";
    rating.value = "0";
    sort.value = "popular";
    language = "";
    loadMovies();
  }
  query.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(loadMovies, 240);
  });
  [genre, rating, sort, mood].forEach((field) =>
    field.addEventListener("change", () => {
      clearTimeout(debounce);
      loadMovies();
    }),
  );
  $("filters").addEventListener("submit", (event) => {
    event.preventDefault();
    clearTimeout(debounce);
    loadMovies();
  });
  $("reset").addEventListener("click", reset);
  $("empty-reset").addEventListener("click", reset);
  $("load-more").addEventListener("click", () => {
    if (!pending) loadMovies(true);
  });
  document.querySelectorAll("#genre-chips .chip").forEach((chip) =>
    chip.addEventListener("click", () => {
      genre.value = chip.dataset.genre;
      clearTimeout(debounce);
      loadMovies();
    }),
  );
  document.querySelectorAll(".lang-tab").forEach((tab) =>
    tab.addEventListener("click", () => {
      language = tab.dataset.language;
      clearTimeout(debounce);
      loadMovies();
    }),
  );
  document.querySelectorAll(".mood-choice").forEach((button) =>
    button.addEventListener("click", () => {
      mood.value = button.dataset.mood;
      clearTimeout(debounce);
      loadMovies();
      $("discover").scrollIntoView({ behavior: "smooth" });
    }),
  );
  $("hero-search")?.addEventListener("submit", (event) => {
    event.preventDefault();
    query.value = $("hero-query").value;
    clearTimeout(debounce);
    loadMovies();
    $("discover").scrollIntoView({ behavior: "smooth" });
  });
  loadMovies();
}
