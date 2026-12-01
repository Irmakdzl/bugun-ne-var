import { addFavorite, removeFavorite, addMyEvent, removeMyEvent } from '../services/events'

export function useEventActions(setEvents) {
  const toggleFavorite = async (event) => {
    try {
      if (event.is_favorite) {
        await removeFavorite(event.id)
        update(event.id, { is_favorite: false })
      } else {
        await addFavorite(event.id)
        update(event.id, { is_favorite: true })
      }
    } catch (e) {
      console.error(e)
    }
  }

  const toggleSave = async (event) => {
    try {
      if (event.is_saved) {
        await removeMyEvent(event.id)
        update(event.id, { is_saved: false })
      } else {
        await addMyEvent(event.id)
        update(event.id, { is_saved: true })
      }
    } catch (e) {
      console.error(e)
    }
  }

  function update(id, patch) {
    setEvents((prev) => {
      if (Array.isArray(prev)) return prev.map((e) => e.id === id ? { ...e, ...patch } : e)
      if (prev && prev.items) return { ...prev, items: prev.items.map((e) => e.id === id ? { ...e, ...patch } : e) }
      if (prev && prev.id === id) return { ...prev, ...patch }
      return prev
    })
  }

  return { toggleFavorite, toggleSave }
}
