document.addEventListener("DOMContentLoaded", () => {
  initUploadForm();
  initGallery();
});

function initUploadForm() {
  const form = document.querySelector(".upload-form");
  if (!form) {
    return;
  }

  const fileInput = document.getElementById("file-input");
  const fileLabel = document.querySelector("[data-file-label]");
  const dropzone = document.querySelector("[data-dropzone]");
  const fileName = document.querySelector("[data-file-name]");

  const updateFileName = () => {
    if (!fileName) {
      return;
    }

    if (fileInput.files && fileInput.files.length > 0) {
      fileName.textContent = fileInput.files[0].name;
      if (fileLabel) {
        fileLabel.textContent = "Change image";
      }
    } else {
      fileName.textContent = "No image selected yet";
      if (fileLabel) {
        fileLabel.textContent = "Choose image";
      }
    }
  };

  if (fileInput) {
    fileInput.addEventListener("change", updateFileName);
  }

  if (dropzone && fileInput) {
    ["dragenter", "dragover"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.add("is-dragover");
      });
    });

    ["dragleave", "drop"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.remove("is-dragover");
      });
    });

    dropzone.addEventListener("drop", (event) => {
      if (event.dataTransfer.files && event.dataTransfer.files.length > 0) {
        fileInput.files = event.dataTransfer.files;
        updateFileName();
      }
    });
  }

  updateFileName();
}

function initGallery() {
  const gallery = document.querySelector("[data-gallery]");
  if (!gallery) {
    return;
  }

  const wrappers = Array.from(gallery.querySelectorAll(".image-wrapper"));
  const countLabel = document.querySelector("[data-gallery-count]");
  const positionLabel = document.querySelector("[data-gallery-position]");
  const titleLabel = document.querySelector("[data-gallery-title]");
  const subtitleLabel = document.querySelector("[data-gallery-subtitle]");
  let currentIndex = 0;

  const updateLabels = () => {
    if (!wrappers.length) {
      if (positionLabel) {
        positionLabel.textContent = "0 / 0";
      }
      return;
    }

    const activeWrapper = wrappers[currentIndex];
    const image = activeWrapper.querySelector("img");
    const alt = image ? image.getAttribute("alt") || "" : "";
    const parts = alt.split("/");
    const filename = parts[parts.length - 1] || alt;
    const group = parts.length > 1 ? parts[0] : "look";

    if (positionLabel) {
      positionLabel.textContent = `${currentIndex + 1} / ${wrappers.length}`;
    }
    if (countLabel) {
      countLabel.textContent = `${wrappers.length} looks ready`;
    }
    if (titleLabel) {
      titleLabel.textContent = filename;
    }
    if (subtitleLabel) {
      subtitleLabel.textContent = `Saved under ${group}`;
    }
  };

  const showImage = (index) => {
    if (!wrappers.length) {
      return;
    }

    wrappers.forEach((wrapper, wrapperIndex) => {
      wrapper.classList.toggle("active", wrapperIndex === index);
    });
    currentIndex = index;
    updateLabels();
  };

  window.changeImage = (offset) => {
    if (!wrappers.length) {
      return;
    }

    const nextIndex = (currentIndex + offset + wrappers.length) % wrappers.length;
    showImage(nextIndex);
  };

  window.toggleFavorite = (index) => {
    const wrapper = wrappers[index];
    if (!wrapper) {
      return;
    }

    const imageSrc = wrapper.querySelector("img").getAttribute("src");
    fetch("/toggle-favorite", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ imageSrc }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (!data.success) {
          return;
        }

        const button = wrapper.querySelector(".favorite-button");
        const icon = button ? button.querySelector("i") : null;
        if (!button || !icon) {
          return;
        }

        const isFavorite = button.classList.toggle("is-favorite");
        icon.className = isFavorite ? "bx bxs-heart" : "bx bx-heart";
      })
      .catch(() => {});
  };

  window.toggleRating = (index, rating) => {
    const wrapper = wrappers[index];
    if (!wrapper) {
      return;
    }

    const imageSrc = wrapper.querySelector("img").getAttribute("src");
    fetch("/toggle-rating", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ imageSrc, rating }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (!data.success) {
          return;
        }

        applyRating(wrapper, rating);
      })
      .catch(() => {});
  };

  window.shareImage = () => {
    const activeImage = gallery.querySelector(".image-wrapper.active img");
    if (!activeImage) {
      return;
    }

    const imageUrl = activeImage.getAttribute("src");
    if (navigator.share) {
      navigator.share({
        title: "Enigma look",
        text: "Take a look at this match.",
        url: imageUrl,
      }).catch(() => {});
      return;
    }

    if (navigator.clipboard && window.location.origin) {
      navigator.clipboard.writeText(`${window.location.origin}${imageUrl}`).catch(() => {});
    }
  };

  document.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
      window.changeImage(-1);
    } else if (event.key === "ArrowRight" || event.key === "ArrowDown") {
      window.changeImage(1);
    }
  });

  wrappers.forEach((wrapper) => {
    const imageSrc = wrapper.querySelector("img").getAttribute("src");
    syncFavorite(wrapper, imageSrc);
    syncRating(wrapper, imageSrc);
  });

  if (wrappers.length) {
    showImage(0);
  }
}

function syncFavorite(wrapper, imageSrc) {
  fetch(`/check-favorite?imageSrc=${encodeURIComponent(imageSrc)}`)
    .then((response) => response.json())
    .then((data) => {
      const button = wrapper.querySelector(".favorite-button");
      const icon = button ? button.querySelector("i") : null;
      if (!button || !icon || !data.isFavorite) {
        return;
      }

      button.classList.add("is-favorite");
      icon.className = "bx bxs-heart";
    })
    .catch(() => {});
}

function syncRating(wrapper, imageSrc) {
  fetch(`/check-ratings?imageSrc=${encodeURIComponent(imageSrc)}`)
    .then((response) => response.json())
    .then((data) => {
      applyRating(wrapper, data.rating || 0);
    })
    .catch(() => {});
}

function applyRating(wrapper, rating) {
  const stars = wrapper.querySelectorAll(".star i");
  stars.forEach((star, index) => {
    star.className = index < rating ? "bx bxs-star" : "bx bx-star";
  });
}
