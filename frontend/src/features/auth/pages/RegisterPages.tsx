import RegisterForm from "../components/RegisterForm";
import Imagefrom from "../../../assets/image_2.jpg"
import "../styles/Auth.css"
import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";

export default function RegisterPages() {
  return (
    <section className="auth-page">
      <div className="register-card">
        <div className="register-card__left">
           <div className="register-card__image">
          <img
            className="register-card__image-element"
            src={Imagefrom}
            alt="Étudiants infirmiers"
          />
        </div>
          <h1>Maîtrisez vos études infirmières</h1>
          <p>
            Rejoignez des milliers d’étudiants infirmiers qui préparent leurs
            examens IFSI avec des quiz interactifs, des fiches et des cas
            cliniques.
          </p>

                  <ul className="register-card__benefits">
            <li>
              <span className="register-card__benefit-icon">
                <CheckCircleRoundedIcon fontSize="small" />
              </span>
              <span>Flashcards de pharmacologie</span>
            </li>

            <li>
              <span className="register-card__benefit-icon">
                <CheckCircleRoundedIcon fontSize="small" />
              </span>
              <span>Schémas d’anatomie et physiologie</span>
            </li>

            <li>
              <span className="register-card__benefit-icon">
                <CheckCircleRoundedIcon fontSize="small" />
              </span>
              <span>Simulateur de scénarios cliniques</span>
            </li>
          </ul>

          
        </div>

        <div className="register-card__right">
          <h2>Créez votre compte</h2>
          <p>Rejoignez la communauté des étudiants infirmiers</p>
          <RegisterForm />
        </div>
      </div>
    </section>
  );
}
