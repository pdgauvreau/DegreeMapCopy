import { createClient } from '@supabase/supabase-js'

// Opened from a "reset your password" email? Read before the client is
// created: it consumes the link and clears it from the address bar.
export const openedFromPasswordReset =
  typeof window !== 'undefined' && window.location.hash.includes('type=recovery')

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY,
)
