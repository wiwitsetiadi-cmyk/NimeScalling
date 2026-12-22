import type { HealthState } from '../hooks/useHealth'

export default function Header({ health, error }: HealthState) {
  const penuh = health !== null && health.queue_length >= health.max_queue

  let label = 'Memeriksa server...'
  let titik = 'bg-secondary'
  if (error) {
    label = 'Offline'
    titik = 'bg-status-error'
  } else if (health) {
    label = penuh
      ? `Antrean penuh ${health.queue_length}/${health.max_queue}`
      : `Online • Menunggu ${health.queue_length}/${health.max_queue}`
    titik = penuh ? 'bg-accent-primary' : 'bg-status-success'
  }

  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle bg-surface px-4 py-3 sm:px-8">
      <div className="flex items-center gap-2">
        <h1 className="text-[28px] font-black leading-tight">NimeScaling</h1>
        <span className="rounded-full border border-border-subtle bg-elevated px-2 py-0.5 text-xs font-semibold text-secondary">
          4x
        </span>
      </div>

      <button
        type="button"
        popoverTarget="info-server"
        className="flex cursor-pointer items-center gap-2 rounded-full border border-border-subtle px-3 py-1.5 text-sm font-medium hover:bg-elevated focus-visible:outline-2 focus-visible:outline-accent-primary"
      >
        <span aria-hidden="true" className={`size-1.5 rounded-full ${titik}`} />
        {label}
      </button>

      <div
        id="info-server"
        popover="auto"
        className="fixed inset-auto top-20 right-4 m-0 w-64 rounded-2xl border border-border-subtle bg-elevated p-4 text-sm text-primary sm:right-8"
      >
        {health ? (
          <dl className="grid grid-cols-2 gap-y-1">
            {[
              ['Device', health.device],
              ['Half (fp16)', health.use_half ? 'aktif' : 'mati'],
              ['Tile', health.tile],
              ['Sisi maks.', `${health.max_input_side} px`],
              ['Upload maks.', `${health.max_upload_mb} MB`],
            ].map(([nama, nilai]) => (
              <div key={nama} className="contents">
                <dt className="text-secondary">{nama}</dt>
                <dd className="text-right">{nilai}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="text-secondary">{error ?? 'Menunggu respons server.'}</p>
        )}
      </div>
    </header>
  )
}