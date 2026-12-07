import { Link } from "react-router-dom";
import logo from "../../assets/logofooter.webp";
import "./Footer.css";

function Footer() {
  return (
    <footer className="footer">
      <div className="footer-container">

        <div className="footer-brand">
          <img src={logo} alt="Flotish" className="footer-logo" />
        </div>

        <div className="footer-center">
          <p className="footer-contact">
            Kontakt: <a href="mailto:kontakt@flotish.pl">kontakt@flotish.pl</a>
          </p>
          <p className="footer-copy">
            © {new Date().getFullYear()} Flotish. All rights reserved.
          </p>
        </div>

        <nav className="footer-legal" aria-label="Dokumenty prawne">
          <Link to="/regulamin">Regulamin serwisu</Link>
          <Link to="/polityka-prywatnosci">Polityka prywatności</Link>
          <Link to="/cookies">Informacja o cookies</Link>
        </nav>

      </div>
    </footer>
  );
}

export default Footer;