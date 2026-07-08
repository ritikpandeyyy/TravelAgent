export function Spinner({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
  const sz = { sm: "h-4 w-4", md: "h-6 w-6", lg: "h-10 w-10" }[size];
  return (
    <div
      className={`${sz} animate-spin rounded-full border-2 border-slate-600 border-t-blue-400`}
      role="status"
      aria-label="Loading"
    />
  );
}

export function PageSpinner() {
  return (
    <div className="flex items-center justify-center min-h-screen bg-slate-950">
      <Spinner size="lg" />
    </div>
  );
}
