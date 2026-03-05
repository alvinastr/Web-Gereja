// === Toggle navbar ===
const navbar = document.querySelector(".custom-navbar");
const navbarNav = document.querySelector(".navbar-nav");
const hamburger = document.querySelector("#hamburger-menu");
const closeMenu = document.querySelector("#close-menu");

hamburger.onclick = (e) => {
  e.preventDefault();
  navbarNav.classList.toggle("active");
  navbar.classList.toggle("active");
};

// === Tutup menu pakai tombol X ===
closeMenu.onclick = (e) => {
  e.preventDefault();
  navbarNav.classList.remove("active");
  navbar.classList.remove("active");
};

// === Tutup navbar jika klik di luar ===
document.addEventListener("click", function (e) {
  if (!navbar.contains(e.target)) {
    navbarNav.classList.remove("active");
    navbar.classList.remove("active");
  }
});

// === Dropdown toggle (mobile) - Handle multiple dropdowns ===
const dropdowns = document.querySelectorAll(".custom-dropdown");

dropdowns.forEach(dropdown => {
  const dropdownBtn = dropdown.querySelector(".dropbtn");
  
  if (dropdownBtn) {
    dropdownBtn.addEventListener("click", function (e) {
      if (window.innerWidth <= 768) {
        e.preventDefault();
        dropdown.classList.toggle("active");
      }
    });
  }
});

// === Feather Icons refresh ===
feather.replace();
