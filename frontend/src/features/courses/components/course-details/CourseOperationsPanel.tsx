
export default function CourseOperationsPanel() {
  return (
    <section className="course-siderbar-card">
      <h2 className="course-siderbar-card__title">Administrative Operation</h2>

      <div className="course-operation-list">
        <button type="button" className="course-operation-button">
          Reprocess Source
        </button>
        <button type="button" className="course-opertion-button">
          Generate Report
        </button>
        <button type="button" className="course-opertion-button">
          Duplicate Course 
        </button>
      </div>
    </section>
  )
}
