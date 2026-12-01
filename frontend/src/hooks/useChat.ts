import { useCallback, useEffect, useReducer, useRef } from 'react'
import { api } from '../lib/api'
import { streamChat } from '../lib/chatStream'
import { chatReducer, initialChatState } from './chatReducer'

interface Options {
  conversationId: string | null
  onConversationCreated: (id: string) => void
}

export function useChat({ conversationId, onConversationCreated }: Options) {
  const [state, dispatch] = useReducer(chatReducer, initialChatState)
  const abortRef = useRef<AbortController | null>(null)
  // Set when this hook itself created the conversation, so we don't reload over the live stream.
  const createdHere = useRef<string | null>(null)

  useEffect(() => {
    if (!conversationId) {
      dispatch({ type: 'reset' })
      return
    }
    if (createdHere.current === conversationId) return
    let cancelled = false
    api.conversation(conversationId).then(
      (c) => !cancelled && dispatch({ type: 'loaded', messages: c.messages }),
      () => !cancelled && dispatch({ type: 'reset' }),
    )
    return () => {
      cancelled = true
    }
  }, [conversationId])

  const send = useCallback(
    async (text: string) => {
      const controller = new AbortController()
      abortRef.current = controller
      dispatch({ type: 'sent', text, tempId: crypto.randomUUID() })
      try {
        for await (const event of streamChat(text, conversationId, controller.signal)) {
          if (event.type === 'conversation' && event.id !== conversationId) {
            createdHere.current = event.id
            onConversationCreated(event.id)
          }
          dispatch({ type: 'stream', event })
        }
      } catch (err) {
        if (controller.signal.aborted) dispatch({ type: 'aborted' })
        else dispatch({ type: 'stream', event: { type: 'error', message: (err as Error).message } })
      }
    },
    [conversationId, onConversationCreated],
  )

  const stop = useCallback(() => abortRef.current?.abort(), [])

  return { ...state, send, stop }
}
