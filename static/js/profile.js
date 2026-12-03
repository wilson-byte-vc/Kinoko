/*
 * Profile page.
 *
 * For now the profile is saved in THIS BROWSER (localStorage), so no database
 * is needed. When the database is ready, only the two functions in the
 * "STORAGE" section below need to change (loadProfile and saveProfile).
 * Everything else on this page stays the same.
 */

/* ============================== STORAGE ============================== */

const STORAGE_KEY = "kinoko.profile";

/*
 * The profile is one plain object:
 *   {
 *     picture:     "data:image/jpeg;base64,..."  (or "" for none),
 *     displayName: "Hana S.",
 *     dateOfBirth: "2004-08-21"                  (YYYY-MM-DD, or ""),
 *     interests:   "anime, photography",
 *     bio:         "Hello!"
 *   }
 */
function loadProfile() {
    try {
        return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
    } catch (error) {
        return {};
    }
}

// Returns true if it saved, false if the browser refused (e.g. storage is full or blocked).
function saveProfile(profile) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
        return true;
    } catch (error) {
        return false;
    }
}

/* ============================ THE PAGE =============================== */

const MAX_PICTURE_MB = 5;
const PICTURE_SIZE = 256; // pictures are cropped to a square this many pixels wide

const $ = (id) => document.getElementById(id);

const viewBox = $("profile-view");
const form = $("profile-form");
const notice = $("profile-notice");

let profile = loadProfile();
let pendingPicture = ""; // the picture shown in the form, not saved until you press Save

/* ---------- drawing ---------- */

// Fill an avatar circle with the picture, or with the first letter of the name.
function drawAvatar(box, picture, name) {
    box.replaceChildren();
    box.classList.toggle("avatar-empty", !picture);

    if (picture) {
        const img = document.createElement("img");
        img.src = picture;
        img.alt = "";
        box.appendChild(img);
    } else {
        box.textContent = (name || "?").trim().charAt(0).toUpperCase() || "?";
    }
}

function formatDate(isoDate) {
    if (!isoDate) return "";
    const [year, month, day] = isoDate.split("-").map(Number);
    return new Date(year, month - 1, day).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "long",
        year: "numeric",
    });
}

function splitInterests(text) {
    return (text || "")
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
}

// Show a value, or a soft "Not set" if it's empty.
function setText(id, value) {
    const el = $(id);
    el.textContent = value || "Not set";
    el.classList.toggle("profile-empty", !value);
}

function drawView() {
    const name = profile.displayName || "";
    const hasAnything = Boolean(
        name || profile.picture || profile.dateOfBirth || profile.interests || profile.bio
    );

    drawAvatar($("view-avatar"), profile.picture, name);

    $("view-name").textContent = name || "Your name";
    $("view-name").classList.toggle("profile-empty", !name);
    $("view-hint").textContent = hasAnything ? "" : "Your profile is empty. Set it up!";

    setText("view-dob", formatDate(profile.dateOfBirth));
    setText("view-bio", profile.bio);

    const interestsBox = $("view-interests");
    interestsBox.replaceChildren();
    const interests = splitInterests(profile.interests);
    if (interests.length === 0) {
        setText("view-interests", "");
    } else {
        interestsBox.classList.remove("profile-empty");
        for (const interest of interests) {
            const chip = document.createElement("span");
            chip.className = "profile-chip";
            chip.textContent = interest;
            interestsBox.appendChild(chip);
        }
    }

    $("edit-btn").textContent = hasAnything ? "Edit profile" : "Set up profile";
}

function showNotice(message) {
    notice.textContent = message;
    notice.hidden = false;
    clearTimeout(showNotice.timer);
    showNotice.timer = setTimeout(() => { notice.hidden = true; }, 4000);
}

/* ---------- switching between view and edit ---------- */

function openEditor() {
    notice.hidden = true;
    clearErrors();

    pendingPicture = profile.picture || "";
    $("display-name").value = profile.displayName || "";
    $("dob").value = profile.dateOfBirth || "";
    $("interests").value = profile.interests || "";
    $("bio").value = profile.bio || "";
    $("picture").value = "";
    drawFormAvatar();

    viewBox.hidden = true;
    form.hidden = false;
    $("display-name").focus();
}

function closeEditor() {
    form.hidden = true;
    viewBox.hidden = false;
    $("edit-btn").focus();
}

function drawFormAvatar() {
    drawAvatar($("form-avatar"), pendingPicture, $("display-name").value);
    $("remove-picture").hidden = !pendingPicture;
}

/* ---------- picture ---------- */

function clearErrors() {
    $("error-picture").textContent = "";
    $("error-dob").textContent = "";
}

// Crop the middle square out of the image and shrink it, so it is small enough to store.
function shrinkImage(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onerror = () => reject(new Error("Couldn't read that file."));
        reader.onload = () => {
            const img = new Image();
            img.onerror = () => reject(new Error("That file isn't a picture we can open."));
            img.onload = () => {
                const side = Math.min(img.width, img.height);
                const canvas = document.createElement("canvas");
                canvas.width = canvas.height = PICTURE_SIZE;
                canvas.getContext("2d").drawImage(
                    img,
                    (img.width - side) / 2, (img.height - side) / 2, side, side,
                    0, 0, PICTURE_SIZE, PICTURE_SIZE
                );
                resolve(canvas.toDataURL("image/jpeg", 0.85));
            };
            img.src = reader.result;
        };
        reader.readAsDataURL(file);
    });
}

$("picture").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    $("error-picture").textContent = "";
    if (!file) return;

    if (!file.type.startsWith("image/")) {
        $("error-picture").textContent = "Please choose an image file.";
        event.target.value = "";
        return;
    }
    if (file.size > MAX_PICTURE_MB * 1024 * 1024) {
        $("error-picture").textContent = `Picture must be smaller than ${MAX_PICTURE_MB} MB.`;
        event.target.value = "";
        return;
    }

    try {
        pendingPicture = await shrinkImage(file);
        drawFormAvatar();
    } catch (error) {
        $("error-picture").textContent = error.message;
        event.target.value = "";
    }
});

$("remove-picture").addEventListener("click", () => {
    pendingPicture = "";
    $("picture").value = "";
    $("error-picture").textContent = "";
    drawFormAvatar();
});

// The letter in the circle follows the name while you type (only when there's no picture).
$("display-name").addEventListener("input", () => {
    if (!pendingPicture) drawFormAvatar();
});

/* ---------- save / cancel ---------- */

function todayAsIso() {
    const now = new Date();
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const day = String(now.getDate()).padStart(2, "0");
    return `${now.getFullYear()}-${month}-${day}`;
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    clearErrors();

    const dob = $("dob").value;
    if (dob && dob > todayAsIso()) {
        $("error-dob").textContent = "Date of birth can't be in the future.";
        $("dob").focus();
        return;
    }

    const updated = {
        picture: pendingPicture,
        displayName: $("display-name").value.trim(),
        dateOfBirth: dob,
        interests: $("interests").value.trim(),
        bio: $("bio").value.trim(),
    };

    if (!saveProfile(updated)) {
        $("error-picture").textContent =
            "Couldn't save. Your browser's storage may be full or blocked. Try a smaller picture.";
        return;
    }

    profile = updated;
    drawView();
    closeEditor();
    showNotice("Profile saved.");
});

$("cancel-btn").addEventListener("click", closeEditor);
$("edit-btn").addEventListener("click", openEditor);

/* ---------- start ---------- */

drawView();
