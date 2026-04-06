import "../../../assets/styles/globals.css"
import heroImage from "../../../assets/image_1.jpg"

export default function HeroSection() {
  return (
    <section className="hero-section">
      <div className="hero-section__container">
        <div className="hero-section__content">
          <span className="hero-section__badge">
            LE GUIDE D'ÉTUDE N° 1 POUR L'IFSI
          </span>

          <h1 className="hero-section__title">
            Révisez vos cours de soins infirmiers plus efficacement
          </h1>

          <p className="hero-section__text">
            La plateforme tout-en-un pour maîtriser le programme de l'IFSI grâce à
            des fiches de révision ciblées, des fiches interactives et des
            quiz d'entraînement.
          </p>

          <div className="hero-section__actions">
            <a href="/register" className="hero-section__button hero-section__button--primary">
              Commencez gratuitement
            </a>

            <a href="/login" className="hero-section__button hero-section__button--secondary">
              se connecter
            </a>
          </div>
        </div>

        <div className="hero-section__visual">
          <div className="hero-section__image-frame">
            <img
              src={heroImage}
              alt="Nursing student revising notes"
              className="hero-section__image"
            />
          </div>
        </div>
      </div>
    </section>
  );
}