import logo from "../../assets/logofooter.webp";
import "./Footer.css";

function Footer() {
  return (
    <footer className="footer">
      <div className="footer-content">
        <div className="footer-brand">
          <img src={logo} alt="Flotish" className="footer-logo" />
        </div>

        <div className="footer-info">
          <p className="footer-contact">Kontakt: <a href="mailto:kontakt@flotish.pl" style={{ color: "inherit", textDecoration: "none" }}>kontakt@flotish.pl</a></p>

          <p className="footer-copyright">
            © 2026 Flotish. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
