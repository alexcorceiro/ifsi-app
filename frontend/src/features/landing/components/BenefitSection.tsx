import BenefitCard from "./BenefitCard"
import "../style/landing.css"

const benefits = [
  {
    icon: "📄",
    title: "Revision Sheets",
    description:
      "High-yield content summarized by experts to help you focus on what truly matters for your exams.",
  },
  {
    icon: "🗂",
    title: "Flashcards",
    description:
      "Interactive study tool with spaced repetition to ensure long-term retention of complex medical terms.",
  },
  {
    icon: "☑",
    title: "Practice Quizzes",
    description:
      "Test your knowledge with thousands of questions formatted exactly like your IFSI official exams.",
  },
];
export default function BenefitSection() {
  return (
   <section className="benefits-section">
      <div className="benefits-section__container">
        <div className="benefits-section__heading">
          <h2>Nos avantages</h2>
          <p>Tout ce dont vous avez besoin pour réussir votre carrière d'infirmière</p>
        </div>

        <div className="benefits-section__grid">
          {benefits.map((item) => (
            <BenefitCard
              key={item.title}
              icon={item.icon}
              title={item.title}
              description={item.description}
            />
          ))}
        </div>
      </div>
    </section>
  )
}
