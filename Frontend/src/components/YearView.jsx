import { useState, useEffect, useLayoutEffect, useRef } from 'react'
import { mono } from '../constants/theme'

/* The semester plan, one academic year at a time.

     left rail         every year, as a small carousel centered on the
                       current one -- click a year to go straight to it
     ▲ / ▼ arrows      previous / next year, sliding the plan vertically
     Page Up / Down    same, from anywhere in the view
     wheel             scrolls within a year taller than the view

   Years are stacked in one track at their natural height. The current year
   sits between two PEEK-tall bands where the neighbouring years show
   through, faded; clicking a faded year moves to it. While a course is
   being dragged, holding it over a faded band (or its arrow, or a year in
   the rail) moves there, so a course can be dropped into any year. */

const PEEK      = 88      // px of each neighbouring year left visible
const YEAR_GAP  = 28      // px between years in the track
const RAIL_ITEM = 68      // px per year in the rail
const DRAG_HOLD = 550     // ms a dragged course hovers on a target before it moves
const STILL_THERE = 200   // ms since the last dragover that still counts as hovering
// Leaves quickly, then eases a long way into place (exponential ease-out)
const SLIDE = 'transform 0.5s cubic-bezier(0.16, 1, 0.3, 1)'

// Neighbouring years fade toward the view's top and bottom edges
const EDGE_FADE = `linear-gradient(to bottom,
  transparent 0, rgba(0,0,0,0.5) ${PEEK * 0.6}px, #000 ${PEEK}px,
  #000 calc(100% - ${PEEK}px), rgba(0,0,0,0.5) calc(100% - ${PEEK * 0.6}px), transparent 100%)`

// Clipped views are positioned by transform alone. The browser can still
// scroll an overflow:hidden box to bring a focused element into view, which
// would silently offset everything -- undo that at once.
const pinScroll = e => { e.currentTarget.scrollTop = 0 }

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

// Hovering a dragged course over an element for DRAG_HOLD ms calls `action`,
// and keeps calling it every DRAG_HOLD ms while the course stays there (so
// holding on "next year" keeps moving down the plan). Returns the drag
// handlers to spread on the element, and whether a hold is under way.
//
// dragover fires every few ms over the element and its children alike, so
// "still there" is "a dragover arrived just now" -- unlike enter/leave, it
// doesn't reset when the pointer crosses onto a child.
function useDragHold(action, enabled) {
  const timer = useRef(null)
  const lastOver = useRef(0)
  const actionRef = useRef(action)
  useEffect(() => { actionRef.current = action })
  const [holding, setHolding] = useState(false)

  const clear = () => { clearTimeout(timer.current); timer.current = null; setHolding(false) }
  useEffect(() => () => clearTimeout(timer.current), [])
  // The drag ended (or the target went away) mid-hold: drop the hold
  const [wasEnabled, setWasEnabled] = useState(enabled)
  if (enabled !== wasEnabled) {
    setWasEnabled(enabled)
    if (!enabled) setHolding(false)
  }
  useEffect(() => {
    if (!enabled) { clearTimeout(timer.current); timer.current = null }
  }, [enabled])

  const fire = () => {
    timer.current = null
    setHolding(false)
    if (performance.now() - lastOver.current < STILL_THERE) actionRef.current()
  }

  if (!enabled) return { holding: false, handlers: {} }
  return {
    holding,
    handlers: {
      onDragOver: () => {
        lastOver.current = performance.now()
        if (!timer.current) { setHolding(true); timer.current = setTimeout(fire, DRAG_HOLD) }
      },
      // relatedTarget is the element entered next; a child of this one isn't leaving
      onDragLeave: e => { if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) clear() },
      onDrop: clear,
    },
  }
}

export default function YearView({ years, index, onIndexChange, terms, renderCell, renderSummary, toolbar, isDragging, layoutKey }) {
  const count = years.length
  const go = i => onIndexChange(Math.max(0, Math.min(count - 1, i)))
  const prev = () => go(index - 1)
  const next = () => go(index + 1)

  const viewportRef = useRef(null)
  const sectionRefs = useRef([])
  const [layout, setLayout] = useState({ tops: [], heights: [], view: 0 })
  // Scroll within the current year (when it's taller than the view); moving
  // years starts back at its top
  const [within, setWithin] = useState({ index, y: 0 })
  // Why the track last moved, which decides how it moves: 'slide' to another
  // year, 'wheel' within a tall one, or 'none' when the page's layout changed
  // under it (e.g. Compact/Detailed) -- then it just settles in place, rather
  // than gliding through other years' semesters to get there
  const [motion, setMotion] = useState('none')
  // Forget the old year's scroll as soon as the year changes, so coming back
  // to it later slides in from its top (not the stale, wheel-speed offset)
  if (within.index !== index) {
    setWithin({ index, y: 0 })
    setMotion('slide')
  }
  const [lastLayoutKey, setLastLayoutKey] = useState(layoutKey)
  if (layoutKey !== lastLayoutKey) {
    setLastLayoutKey(layoutKey)
    setMotion('none')
  }
  const withinY = within.index === index ? within.y : 0

  // Measure each year's place in the track, and the view's height
  useLayoutEffect(() => {
    const measure = () => {
      const secs = sectionRefs.current.slice(0, count)
      setLayout({
        tops:    secs.map(el => el?.offsetTop ?? 0),
        heights: secs.map(el => el?.offsetHeight ?? 0),
        view:    viewportRef.current?.clientHeight ?? 0,
      })
    }
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(viewportRef.current)
    sectionRefs.current.slice(0, count).forEach(el => el && observer.observe(el))
    return () => observer.disconnect()
  }, [count, years])

  const room     = Math.max(0, layout.view - PEEK * 2)
  const overflow = Math.max(0, (layout.heights[index] ?? 0) - room)
  const offset   = PEEK - (layout.tops[index] ?? 0) - Math.min(withinY, overflow)

  // Wheel scrolls within a tall year; it never changes years by itself
  useEffect(() => {
    const vp = viewportRef.current
    const onWheel = e => {
      if (!overflow) return
      e.preventDefault()
      setMotion('wheel')
      setWithin(w => {
        const y = (w.index === index ? w.y : 0) + e.deltaY
        return { index, y: Math.max(0, Math.min(overflow, y)) }
      })
    }
    vp.addEventListener('wheel', onWheel, { passive: false })
    return () => vp.removeEventListener('wheel', onWheel)
  }, [index, overflow])
  const transition = prefersReducedMotion() || motion === 'none' ? 'none'
    : motion === 'wheel' ? 'transform 0.12s ease-out'
    : SLIDE

  const onKeyDown = e => {
    if (e.target.closest('input, textarea, select')) return
    if (e.key === 'PageUp')   { e.preventDefault(); prev() }
    if (e.key === 'PageDown') { e.preventDefault(); next() }
  }

  const columns = {
    display: 'grid',
    gridTemplateColumns: `repeat(${terms.length}, minmax(0, 1fr))`,
    columnGap: '22px',
  }
  const shortYear = i => `Year ${i + 1} · ${years[i].ay}–${String(years[i].ay + 1).slice(-2)}`

  return (
    <div onKeyDown={onKeyDown} style={{ flex: 1, minHeight: 0, display: 'flex', gap: '28px', paddingRight: '40px' }}>
      <YearRail years={years} index={index} onSelect={go} transition={SLIDE} isDragging={isDragging} />

      <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        {/* The current year's numbers, and the page's plan actions (the rail
            already names the current year) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '24px', paddingBottom: '4px' }}>
          <div style={{ flex: 1, minWidth: 0 }}>{renderSummary?.(years[index])}</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
            {toolbar}
          </div>
        </div>

        <div style={{ flex: 1, minHeight: 0, position: 'relative' }}>
          {/* The track: every year, the current one between the fade bands */}
          <div ref={viewportRef} onScroll={pinScroll} style={{
            position: 'absolute', inset: 0, overflow: 'hidden',
            WebkitMaskImage: EDGE_FADE, maskImage: EDGE_FADE,
          }}>
            <div style={{ transform: `translateY(${offset}px)`, transition, display: 'flex', flexDirection: 'column', gap: `${YEAR_GAP}px` }}>
              {years.map((row, rowIdx) => {
                const current = rowIdx === index
                return (
                  <section
                    key={row.ay}
                    ref={el => { sectionRefs.current[rowIdx] = el }}
                    aria-label={`Year ${rowIdx + 1}, ${row.ay}–${row.ay + 1}`}
                    aria-hidden={!current}
                    onClick={current ? undefined : () => go(rowIdx)}
                    title={current ? undefined : `Go to ${shortYear(rowIdx)}`}
                    style={{
                      padding: '0 4px',
                      cursor: current ? undefined : 'pointer',
                      opacity: current ? 1 : 0.55,
                      transition: 'opacity 0.5s',
                    }}
                  >
                    {/* Other years are only a preview: nothing inside them is interactive */}
                    <div inert={!current} style={{ pointerEvents: current ? undefined : 'none' }}>
                      {/* Term titles only on the current year. Faded out rather
                          than removed, so years keep their height and the
                          track doesn't jump as they come and go. */}
                      <div aria-hidden={!current} style={{
                        ...columns, marginBottom: '14px',
                        opacity: current ? 1 : 0, transition: 'opacity 0.4s',
                      }}>
                        {row.cells.map(cell => {
                          const label = terms.find(t => t.term === cell.term).label
                          return (
                            <p key={cell.term} className="uppercase" style={{
                              ...mono, fontSize: '12px', letterSpacing: '0.2em', color: '#4a2216', fontWeight: 700,
                              borderBottom: '1px solid #ddd3c9', paddingBottom: '9px',
                            }}>
                              {label}
                              {cell.term !== 'unsure' && (
                                <span style={{ fontWeight: 400, color: '#998b7e', marginLeft: '8px' }}>{cell.year}</span>
                              )}
                            </p>
                          )
                        })}
                      </div>
                      <div style={{ ...columns, alignItems: 'start' }}>
                        {row.cells.map(cell => (
                          <div key={cell.term} style={{ display: 'flex', flexDirection: 'column', gap: '14px', minWidth: 0 }}>
                            {renderCell(cell, row, rowIdx)}
                          </div>
                        ))}
                      </div>
                    </div>
                  </section>
                )
              })}
            </div>
          </div>

          {/* Arrows sit over the faded neighbours they lead to */}
          <YearArrow direction="up" onClick={prev} isDragging={isDragging}
            target={index > 0 ? shortYear(index - 1) : null} />
          <YearArrow direction="down" onClick={next} isDragging={isDragging}
            target={index < count - 1 ? shortYear(index + 1) : null} />
        </div>
      </div>
    </div>
  )
}

// ── Previous / next year: three stacked strokes in the fade band ──
// A pulse runs through them in the direction of travel and the group drifts
// gently that way, so it reads as something to press; hovering (or holding
// a dragged course over it) quickens the pulse.
//
// While a course is being dragged, the whole fade band is a hold target, not
// just the arrow: it says where it leads, and fills while the course is held
// there. Otherwise only the arrow takes the pointer, so the faded year
// underneath stays clickable.
function YearArrow({ direction, onClick, target, isDragging }) {
  const [hovered, setHovered] = useState(false)
  const { holding, handlers } = useDragHold(onClick, isDragging && !!target)
  if (!target) return null
  const up = direction === 'up'
  const hot = hovered || isDragging
  return (
    <div {...handlers} style={{
      position: 'absolute', left: 0, right: 0, [up ? 'top' : 'bottom']: 0, height: `${PEEK}px`,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      pointerEvents: isDragging ? 'auto' : 'none',
    }}>
      {isDragging && <>
        {/* The band itself: a soft wash with a dashed edge toward the current year */}
        <span aria-hidden="true" style={{
          position: 'absolute', inset: '6px 0',
          backgroundColor: holding ? 'rgba(127,29,29,0.08)' : 'rgba(127,29,29,0.04)',
          [up ? 'borderBottom' : 'borderTop']: '1px dashed rgba(127,29,29,0.45)',
          borderRadius: '6px', transition: 'background-color 0.2s',
        }} />
        {/* Fills across the band while the course is held there */}
        <span aria-hidden="true" style={{
          position: 'absolute', left: 0, [up ? 'bottom' : 'top']: '6px', height: '2px',
          width: holding ? '100%' : '0%', backgroundColor: '#7f1d1d',
          transition: holding ? `width ${DRAG_HOLD}ms linear` : 'none',
        }} />
        <span className="uppercase" style={{
          ...mono, position: 'absolute', left: 'calc(50% + 48px)',
          fontSize: '10px', letterSpacing: '0.14em', color: '#7f1d1d', whiteSpace: 'nowrap',
        }}>
          Hold for {target}
        </span>
      </>}
      <button
        onClick={onClick}
        aria-label={`${up ? 'Previous' : 'Next'} year: ${target}`}
        title={target}
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        className={`year-arrow${hot ? ' is-hot' : ''}`}
        style={{
          position: 'relative', pointerEvents: 'auto',
          width: '72px', height: '48px', padding: 0,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: hot ? '#7f1d1d' : '#4a2216',
          // A soft pool of page colour so the strokes read over the faded year
          background: 'radial-gradient(closest-side, rgba(241,238,235,0.9), rgba(241,238,235,0))',
          border: 'none', cursor: 'pointer',
          transition: 'color 0.2s',
        }}
      >
        {/* Drawn pointing up; the down arrow is the same thing turned over, so its pulse runs downward */}
        <span style={{ display: 'flex', transform: up ? undefined : 'rotate(180deg)' }}>
          <svg className="year-arrow__strokes" width="30" height="24" viewBox="0 0 30 24" fill="none"
            stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            {/* Bottom to top: the order the pulse travels */}
            <path d="M8 20l7-3.5 7 3.5"   style={{ animationDelay: '0s' }} />
            <path d="M6 13.5l9-4.5 9 4.5" style={{ animationDelay: '0.16s' }} />
            <path d="M4 7l11-5.5 11 5.5"  style={{ animationDelay: '0.32s' }} />
          </svg>
        </span>
      </button>
    </div>
  )
}

// ── Year carousel: every year, centered on the current one ──
function YearRail({ years, index, onSelect, transition, isDragging }) {
  const motion = prefersReducedMotion() ? 'none' : transition
  return (
    <nav aria-label="Years" onScroll={pinScroll} style={{
      width: '124px', flexShrink: 0, position: 'relative', overflow: 'hidden',
      // Years fade out toward the rail's ends
      WebkitMaskImage: 'linear-gradient(to bottom, transparent 0, #000 18%, #000 82%, transparent 100%)',
      maskImage: 'linear-gradient(to bottom, transparent 0, #000 18%, #000 82%, transparent 100%)',
    }}>
      {/* Guide line with the current-year marker fixed at the center */}
      <span style={{ position: 'absolute', left: '6px', top: 0, bottom: 0, width: '1px', backgroundColor: '#ddd3c9' }} />
      <span style={{
        position: 'absolute', left: '3px', top: '50%', width: '7px', height: '7px', marginTop: '-3.5px',
        borderRadius: '50%', backgroundColor: '#7f1d1d',
      }} />

      <ol style={{
        position: 'absolute', left: 0, right: 0, top: '50%',
        transform: `translateY(${-(index + 0.5) * RAIL_ITEM}px)`,
        transition: motion, listStyle: 'none', margin: 0, padding: 0,
      }}>
        {years.map((row, i) => (
          <li key={row.ay} style={{ height: `${RAIL_ITEM}px` }}>
            <RailYear row={row} number={i + 1} distance={Math.abs(i - index)} onClick={() => onSelect(i)} isDragging={isDragging} />
          </li>
        ))}
      </ol>
    </nav>
  )
}

function RailYear({ row, number, distance, onClick, isDragging }) {
  const [hovered, setHovered] = useState(false)
  const active = distance === 0
  const { holding, handlers } = useDragHold(onClick, isDragging && !active)
  const lit = hovered || holding
  const credits = row.cells.reduce((sum, cell) =>
    sum + cell.sems.reduce((s, sem) => s + sem.courses.reduce((c, course) => c + course.credits, 0), 0), 0)
  return (
    <button
      onClick={onClick}
      aria-current={active ? 'true' : undefined}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      {...handlers}
      style={{
        ...mono,
        width: '100%', height: '100%', padding: '0 0 0 20px',
        display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start',
        textAlign: 'left', background: 'none', border: 'none', cursor: active ? 'default' : 'pointer',
        opacity: active || lit ? 1 : Math.max(0.35, 1 - distance * 0.25),
        transform: `scale(${active ? 1 : 0.86})`, transformOrigin: 'left center',
        transition: 'opacity 0.3s, transform 0.4s cubic-bezier(0.22, 1, 0.36, 1)',
      }}
    >
      <span className="uppercase" style={{
        fontSize: active ? '15px' : '12px', fontWeight: 700, letterSpacing: '0.12em',
        color: active || lit ? '#7f1d1d' : '#4a2216',
        transition: 'color 0.15s',
      }}>
        Year {number}
      </span>
      <span style={{ fontSize: '10px', color: '#756859', marginTop: '3px', whiteSpace: 'nowrap' }}>
        {row.ay}–{String(row.ay + 1).slice(-2)}{credits > 0 && <> · {credits} cr</>}
      </span>
    </button>
  )
}
