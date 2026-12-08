import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import logo from "../../assets/logo.webp";
import "./Navbar.css";

function Navbar() {
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const dialogRef = useRef(null);
  const toggleRef = useRef(null);

  useEffect(() => {
    dialogRef.current?.close();
  }, [location.key]);

  useEffect(() => {
    const mobileViewport = window.matchMedia("(max-width: 850px)");
    const handleViewportChange = (event) => {
      if (!event.matches) {
        dialogRef.current?.close();
      }
    };

    mobileViewport.addEventListener("change", handleViewportChange);
    return () => {
      mobileViewport.removeEventListener("change", handleViewportChange);
    };
  }, []);

  const closeMenu = () => dialogRef.current?.close();

  const handleMenuClose = () => {
    setMobileOpen(false);
    toggleRef.current?.focus();
  };

  const isActive = (path) => {
    return location.pathname === path;
  };

  const getLinkClassName = (path) => {
    return isActive(path) ? "navbar-link-active" : "";
  };

  return (
    <>
      <nav className="navbar">
        <Link
          to="/"
          className="navbar-logo-link"
          aria-label="Flotish - strona główna"
        >
          <img src={logo} alt="Flotish" className="navbar-logo" />
        </Link>

        <div className="navbar-links">
          <Link to="/oferta" className={getLinkClassName("/oferta")}>
            Oferta
          </Link>

          <Link to="/podglad" className={getLinkClassName("/podglad")}>
            Podgląd
          </Link>

          <Link to="/dolacz" className={getLinkClassName("/dolacz")}>
            Dołącz do nas
          </Link>

          <Link to="/login" className="navbar-login-link">
            Zaloguj się
          </Link>
        </div>

        <button
          ref={toggleRef}
          type="button"
          className="navbar-mobile-toggle"
          aria-label="Otwórz menu"
          aria-expanded={mobileOpen}
          aria-controls="public-navigation-dialog"
          aria-haspopup="dialog"
          onClick={() => {
            dialogRef.current.showModal();
            setMobileOpen(true);
          }}
        >
          <span></span>
          <span></span>
          <span></span>
        </button>
      </nav>

      <dialog
        ref={dialogRef}
        id="public-navigation-dialog"
        className="navbar-mobile-dialog"
        aria-label="Menu główne"
        onClose={handleMenuClose}
        onClick={(event) => {
          if (event.target === event.currentTarget) closeMenu();
        }}
      >
        <div className="navbar-mobile-menu">
          <div className="navbar-mobile-menu-top">
            <span>MENU</span>

            <button
              type="button"
              className="navbar-mobile-close"
              aria-label="Zamknij menu"
              onClick={closeMenu}
            >
              ×
            </button>
          </div>

          <nav className="navbar-mobile-links" aria-label="Nawigacja główna">
            <Link to="/" className={getLinkClassName("/")} onClick={closeMenu}>
              Strona główna
            </Link>

            <Link to="/oferta" className={getLinkClassName("/oferta")} onClick={closeMenu}>
              Oferta
            </Link>

            <Link to="/podglad" className={getLinkClassName("/podglad")} onClick={closeMenu}>
              Podgląd
            </Link>

            <Link to="/dolacz" className={getLinkClassName("/dolacz")} onClick={closeMenu}>
              Dołącz do nas
            </Link>

            <Link to="/login" className="navbar-mobile-login" onClick={closeMenu}>
              Zaloguj się
            </Link>
          </nav>
        </div>
      </dialog>
    </>
  );
}

export default Navbar;
