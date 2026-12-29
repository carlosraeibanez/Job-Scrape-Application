export type SortOrder = "newest" | "oldest";

interface SortControlProps {
  sort: SortOrder;
  onSortChange: (sort: SortOrder) => void;
}

export function SortControl({ sort, onSortChange }: SortControlProps) {
  return (
    <div className="header-controls" role="group" aria-label="Sort by posting date">
      <button
        type="button"
        className={`btn btn-xs ${sort === "newest" ? "btn-active" : ""}`}
        onClick={() => onSortChange("newest")}
      >
        Newest
      </button>
      <button
        type="button"
        className={`btn btn-xs ${sort === "oldest" ? "btn-active" : ""}`}
        onClick={() => onSortChange("oldest")}
      >
        Oldest
      </button>
    </div>
  );
}
