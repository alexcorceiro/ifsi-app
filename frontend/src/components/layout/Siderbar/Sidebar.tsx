import { NavLink, useNavigate } from "react-router-dom";
import "./Sidebar.css";
import logo from "../../../assets/ChatGPT Image 16 mars 2026, 18_20_18.png";

const mainLinks = [
  { label: "Accueil", to: "/home" },
  { label: "Bibliothèque", to: "/library" },
  { label: "Révision", to: "/revision-sheets" },
  { label: "Flashcards", to: "/flashcards" },
  { label: "Collections", to: "/collections" },
  { label: "Recherche", to: "/search" },
];

const personalLinks = [
  { label: "Progression", to: "/progress" },
  { label: "Analytics", to: "/analytics" },
];

export default function Sidebar() {
  const navigate = useNavigate();

  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <img className="sidebar__brand-logo" src={logo} alt="Logo IFSI" />
      </div>

      <nav className="sidebar__nav">
        {mainLinks.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              isActive
                ? "sidebar__link sidebar__link--active"
                : "sidebar__link"
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar__section-title">Personnel</div>

      <nav className="sidebar__nav sidebar__nav--secondary">
        {personalLinks.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              isActive
                ? "sidebar__link sidebar__link--active"
                : "sidebar__link"
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar__actions">
        <button
          type="button"
          className="sidebar__primary-btn"
          onClick={() => navigate("/revision-sessions/new")}
        >
          Nouvelle fiche
        </button>

        <button
          type="button"
          className="sidebar__secondary-btn"
          onClick={() => navigate("/revision-session")}
        >
          Démarrer une session
        </button>
      </div>
    </aside>
  );
}