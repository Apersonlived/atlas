export function LoadingRows({ rows = 4 }: { rows?: number }) {
  return (
    <div className="skeleton-list" role="status">
      <span className="sr-only">Loading</span>
      {Array.from({ length: rows }, (_, index) => (
        <div className="skeleton-row" key={index} aria-hidden="true">
          <span className="skeleton skeleton--check" />
          <span className="skeleton skeleton--text" />
          <span className="skeleton skeleton--short" />
        </div>
      ))}
    </div>
  )
}
