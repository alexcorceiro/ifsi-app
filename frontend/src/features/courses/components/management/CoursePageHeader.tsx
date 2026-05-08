import { useNavigate } from "react-router"

export default function CoursePageHeader() {
  const navigate = useNavigate()

  return (
    <div className="courses-page-header">
      <div>
        <p className="courses-page-header__eyebrow">Espace académique</p>
        <h1 className="courses-page-header__title">Gestion des Cours</h1>
      </div>

      <button className="courses-page-header__button" type="button"
      onClick={() => navigate("/management/courses/new")}
      >
        + Créer un cours
      </button>
    </div>
  )
}
