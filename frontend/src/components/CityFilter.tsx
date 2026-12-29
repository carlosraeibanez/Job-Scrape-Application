interface CityFilterProps {
  cities: string;
  onCitiesChange: (value: string) => void;
}

export function CityFilter({ cities, onCitiesChange }: CityFilterProps) {
  return (
    <div className="header-controls">
      <input
        className="input input-xs"
        type="search"
        aria-label="Filter by city or multiple cities"
        placeholder="City1, City2..."
        value={cities}
        onChange={(e) => onCitiesChange(e.target.value)}
      />
    </div>
  );
}
