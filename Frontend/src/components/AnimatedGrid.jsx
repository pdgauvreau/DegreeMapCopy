import { useEffect, useState } from 'react'

function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(
    () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )

  useEffect(() => {
    const query = window.matchMedia('(prefers-reduced-motion: reduce)')
    const handler = (e) => setReduced(e.matches)
    query.addEventListener('change', handler)
    return () => query.removeEventListener('change', handler)
  }, [])

  return reduced
}

export default function AnimatedGrid({ speed = '8s', opacity = 0.05, gridSize = 80 }) {
  const mask = 'radial-gradient(ellipse at center, rgba(0,0,0,1) 0%, rgba(0,0,0,0.4) 55%, rgba(0,0,0,0) 90%)'
  const prefersReducedMotion = usePrefersReducedMotion()

  return (
    <div className="fixed inset-0 overflow-hidden pointer-events-none" aria-hidden="true">
      <div style={{
        position: 'absolute',
        top: '-50%', left: '-50%',
        width: '200%', height: '200%',
        transform: 'rotate(30deg)',
        backgroundImage:
          `linear-gradient(rgba(0,0,0,${opacity}) 1px, transparent 1px),` +
          `linear-gradient(90deg, rgba(0,0,0,${opacity}) 1px, transparent 1px)`,
        backgroundSize: `${gridSize}px ${gridSize}px`,
        animation: prefersReducedMotion ? 'none' : `gridScroll ${speed} linear infinite`,
        '--grid-scroll-distance': `${gridSize}px`,
        WebkitMaskImage: mask,
        maskImage: mask,
      }} />
    </div>
  )
}
