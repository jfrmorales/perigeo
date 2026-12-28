// Una órbita con su satélite en el punto más cercano. Dibujo propio.
export function Icon() {
  return (
    <svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" strokeWidth="2">
      <ellipse cx="12" cy="12" rx="10" ry="6" transform="rotate(-35 12 12)" />
      <circle cx="9.5" cy="12" r="3" fill="currentColor" stroke="none" />
      <circle cx="19" cy="5.5" r="2" fill="currentColor" stroke="none" />
    </svg>
  );
}
