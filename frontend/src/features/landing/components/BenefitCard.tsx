type BenefitCardProps = {
  title: string;
  description: string;
  icon: string;
};

export default function BenefitCard({
  title,
  description,
  icon,
}: BenefitCardProps) {
  return (
    <article className="benefit-card">
      <div className="benefit-card__icon">{icon}</div>
      <h3 className="benefit-card__title">{title}</h3>
      <p className="benefit-card__description">{description}</p>
    </article>
  );
}