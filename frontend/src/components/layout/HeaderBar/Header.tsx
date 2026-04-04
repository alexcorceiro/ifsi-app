import "./Header.css"
import logoAPP from "../../../assets/logo_app_1.png"

export default function Header() {
  return (
    <div>
        <header className="site-header">
            <div className="site-header__container">
                <a href="/" className="site-header__brand">
                <div className="site-header__logo">
                    <img src={logoAPP} alt="logo"/>
                </div>
                <div className="site-header__brand-text">
                    <span>Nurse</span>
                </div>
                </a>

                <nav className="site-header__nav">
                    <a href="/register" className="site-header__link">
                        inscription
                    </a>
                    <a href="/login" className="site-header__login" arial-label="Login">
                        <a>Se connecter</a>
                    </a>
                </nav>
            </div>
        </header>
    </div>
  )
}
