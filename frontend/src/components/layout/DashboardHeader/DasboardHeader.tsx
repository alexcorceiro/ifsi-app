import "./styles/dashboardheader.css"

export default function DasboardHeader() {
  return (
     <header className="dashboard-header">
      <div className="dashboard-header__container">
        <a href="/home" className="dashboard-header__brand">
          <div className="dashboard-header__logo">+</div>
          <span>IFSI Révise</span>
        </a>

        <div className="dashboard-header__search">
          <input
            type="text"
            placeholder="Rechercher anatomie, pharmacologie ou éthique..."
          />
        </div>

        <div className="dashboard-header__actions">
          <button className="dashboard-header__icon">🔔</button>
          <button className="dashboard-header__avatar">👩</button>
        </div>
      </div>
    </header>
  )
}
