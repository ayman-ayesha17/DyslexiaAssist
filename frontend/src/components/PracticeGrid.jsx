import { useEffect, useMemo, useState } from "react"

/*
 * PracticeGrid
 *
 * Reusable practice component for:
 * - Alphabets
 * - Numbers
 * - Words
 * - Sentences
 *
 * Keyboard controls:
 * ←  Previous page
 * →  Next page
 * Enter / Space  Hear selected item
 */

function PracticeGrid({
  items = [],
  itemsPerPage = 10,
  title,
  onHear,
}) {
  const [page, setPage] = useState(0)
  const [selectedItem, setSelectedItem] = useState(null)

  const totalPages = Math.max(
    1,
    Math.ceil(items.length / itemsPerPage)
  )

  /*
   * Reset the page whenever the learning category changes.
   */
  useEffect(() => {
    setPage(0)
    setSelectedItem(items[0] ?? null)
  }, [items])

  /*
   * Keep the current page valid if the number of items changes.
   */
  useEffect(() => {
    setPage((current) =>
      Math.min(current, totalPages - 1)
    )
  }, [totalPages])

  const visibleItems = useMemo(() => {
    const start = page * itemsPerPage

    return items.slice(
      start,
      start + itemsPerPage
    )
  }, [items, page, itemsPerPage])

  /*
   * Keyboard navigation.
   */
  useEffect(() => {
    function handleKeyDown(event) {
      // Don't capture arrows while typing in an input.
      const tag = event.target?.tagName?.toLowerCase()

      if (
        tag === "input" ||
        tag === "textarea" ||
        tag === "select"
      ) {
        return
      }

      if (event.key === "ArrowRight") {
        event.preventDefault()

        setPage((current) =>
          Math.min(current + 1, totalPages - 1)
        )
      }

      if (event.key === "ArrowLeft") {
        event.preventDefault()

        setPage((current) =>
          Math.max(current - 1, 0)
        )
      }

      if (
        (event.key === "Enter" || event.key === " ") &&
        selectedItem
      ) {
        event.preventDefault()

        if (onHear) {
          onHear(selectedItem)
        }
      }
    }

    window.addEventListener(
      "keydown",
      handleKeyDown
    )

    return () => {
      window.removeEventListener(
        "keydown",
        handleKeyDown
      )
    }
  }, [
    totalPages,
    selectedItem,
    onHear,
  ])

  return (
    <div className="practice-grid-wrapper">

      {title && (
        <div className="practice-grid-heading">
          <h3>{title}</h3>

          <span>
            {page + 1} / {totalPages}
          </span>
        </div>
      )}

      <div className="practice-grid">
        {visibleItems.map((item) => {
          const isSelected =
            selectedItem === item

          return (
            <button
              key={item}
              type="button"
              onClick={() => {
                setSelectedItem(item)
                if (onHear) {
                  onHear(item)
                }
              }}
              className={`practice-item ${
                isSelected
                  ? "practice-item-selected"
                  : ""
              }`}
              aria-label={`Practice ${item}`}
            >
              {item}
            </button>
          )
        })}
      </div>

      <div className="practice-navigation">

        <button
          type="button"
          onClick={() =>
            setPage((current) =>
              Math.max(current - 1, 0)
            )
          }
          disabled={page === 0}
          className="navigation-button"
        >
          ← Previous
        </button>

        <div className="keyboard-hint">
          <span>← →</span>
          <small>Navigate</small>
        </div>

        <button
          type="button"
          onClick={() =>
            setPage((current) =>
              Math.min(
                current + 1,
                totalPages - 1
              )
            )
          }
          disabled={
            page === totalPages - 1
          }
          className="navigation-button"
        >
          Next →
        </button>

      </div>

      <p className="practice-keyboard-help">
        Use <strong>←</strong> and{" "}
        <strong>→</strong> to move •{" "}
        <strong>Enter</strong> or{" "}
        <strong>Space</strong> to hear
      </p>

    </div>
  )
}

export default PracticeGrid