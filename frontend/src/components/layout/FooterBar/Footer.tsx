import "./footer.css";

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="site-footer__container">
        <a href="/" className="site-footer__brand">
          <div className="site-footer__logo">+</div>
          <span>NursePrep</span>
        </a>

        <div className="site-footer__links">
          <a href="/privacy">Privacy Policy</a>
          <a href="/terms">Terms of Service</a>
          <a href="/contact">Contact</a>
        </div>

        <p className="site-footer__copy">
          © 2024 NursePrep. All rights reserved.
        </p>
      </div>
    </footer>
  );
}