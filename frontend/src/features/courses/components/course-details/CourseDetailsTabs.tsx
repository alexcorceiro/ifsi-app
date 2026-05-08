import type { CourseDetailsTabKey } from "../../types/course.type";

interface CourseDetailsTabsProps {
  activeTab: CourseDetailsTabKey;
  onChange: (tab: CourseDetailsTabKey) => void;
}

const tabs: { key: CourseDetailsTabKey; label: string }[] = [
  { key: "general", label: "General Info" },
  { key: "sources", label: "Sources" },
  { key: "sections", label: "Sections" },
  { key: "versions", label: "Versions" },
  { key: "tags", label: "Tags" },
];

export default function CourseDetailsTabs({
  activeTab,
  onChange,
}: CourseDetailsTabsProps) {
  return (
    <div className="course-details-tabs">
      {tabs.map((tab) => (
        <button
          key={tab.key}
          type="button"
          className={`course-details-tabs__button ${
            activeTab === tab.key ? "course-details-tabs__button--active" : ""
          }`}
          onClick={() => onChange(tab.key)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}
