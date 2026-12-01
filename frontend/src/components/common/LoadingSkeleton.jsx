export default function LoadingSkeleton({ count = 8 }) {
  return (
    <div className="events-grid">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="event-card skeleton-card">
          <div className="skeleton skeleton-image" />
          <div className="event-card-body">
            <div className="skeleton skeleton-line" style={{ width: '60%' }} />
            <div className="skeleton skeleton-line" style={{ width: '90%', height: 20 }} />
            <div className="skeleton skeleton-line" style={{ width: '70%' }} />
            <div className="skeleton skeleton-line" style={{ width: '40%' }} />
          </div>
        </div>
      ))}
    </div>
  )
}
