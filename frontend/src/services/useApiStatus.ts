import { useCallback, useEffect, useRef, useState } from 'react';
import { getHealth, getReadiness } from './api';
import type { DatabaseReadiness } from './api';

export type ConnectionState = 'checking' | 'connected' | 'offline';

export function useApiStatus() {
  const [connection, setConnection] = useState<ConnectionState>('checking');
  const [database, setDatabase] = useState<DatabaseReadiness | null>(null);
  const request = useRef<AbortController | null>(null);

  const check = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    try {
      await getHealth(controller.signal);
      if (controller.signal.aborted) return;
      setConnection('connected');
      try {
        const ready = await getReadiness(controller.signal);
        if (!controller.signal.aborted) setDatabase(ready);
      } catch {
        if (!controller.signal.aborted) setDatabase(null);
      }
    } catch {
      if (!controller.signal.aborted) setConnection('offline');
    }
  }, []);

  const refresh = useCallback(async () => {
    setConnection('checking');
    setDatabase(null);
    await check();
  }, [check]);

  useEffect(() => {
    let mounted = true;
    // The initial request is asynchronous and must not start after cleanup.
    queueMicrotask(() => {
      if (mounted) void check();
    });
    return () => {
      mounted = false;
      request.current?.abort();
    };
  }, [check]);

  return { connection, database, refresh };
}
