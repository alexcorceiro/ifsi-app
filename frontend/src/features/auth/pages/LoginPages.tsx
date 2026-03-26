import LoginForm from "../components/LoginForm"
import "../styles/Auth.css"

export default function LoginPages() {
  return (
     <section className="auth-page auth-page--centered">
      <div className="login-card">
        <div className="login-card__top">
          <div className="login-card__logo">+</div>
          <p className="login-card__brand">IFSI REVISION APP</p>
        </div>
        <div className="login-card__body">
          <h1>Bienvenue</h1>
          <p>Pret a maitriser vos revision infermier </p>
          <LoginForm/>
        </div>
      </div>
    </section>
  )
}
