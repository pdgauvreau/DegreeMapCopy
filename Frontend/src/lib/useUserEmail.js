import { useEffect, useState } from 'react'
import { supabase } from './supabaseClient'

// The signed-in user's email, for the header. Empty until the session loads,
// and kept current if the user changes (e.g. signs in as someone else).
export function useUserEmail() {
  const [email, setEmail] = useState('')

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => setEmail(session?.user?.email ?? ''))
    const { data } = supabase.auth.onAuthStateChange((_event, session) => setEmail(session?.user?.email ?? ''))
    return () => data.subscription.unsubscribe()
  }, [])

  return email
}
