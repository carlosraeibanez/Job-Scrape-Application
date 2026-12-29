interface FiltersProps {
  racingOnly: boolean;
  onToggleRacing: () => void;
  earlyOnly: boolean;
  onToggleEarly: () => void;
}

export function Filters({
  racingOnly,
  onToggleRacing,
  earlyOnly,
  onToggleEarly,
}: FiltersProps) {
  return (
    <div className="header-controls" role="group" aria-label="Role filters">
      <button
        type="button"
        className={`btn btn-xs ${racingOnly ? "btn-active" : ""}`}
        onClick={onToggleRacing}
      >
        Racing
      </button>
      <button
        type="button"
        className={`btn btn-xs ${earlyOnly ? "btn-active" : ""}`}
        onClick={onToggleEarly}
      >
        New Grad / Internships
      </button>
    </div>
  );
}
