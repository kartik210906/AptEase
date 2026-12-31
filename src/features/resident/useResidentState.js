import { useCallback, useEffect, useRef, useState } from 'react';
import { getResidentState, saveResidentState } from '../../lib/residentApi.js';

function readLocal(storageKey, fallback) {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved !== null) return saved;
  } catch { /* Use the supplied demo data when local storage is empty or unavailable. */ }
  return typeof fallback === 'function' ? fallback() : fallback;
}

export function useResidentState(module, storageKey, fallback) {
  const [value, setValueRaw] = useState(() => readLocal(storageKey, fallback));
  const [apiStatus, setApiStatus] = useState('connecting');
  const [ready, setReady] = useState(false);
  const latest = useRef(value);
  const dirty = useRef(false);
  latest.current = value;

  const setValue = useCallback(nextValue => {
    dirty.current = true;
    setValueRaw(previous => {
      const next = typeof nextValue === 'function' ? nextValue(previous) : nextValue;
      latest.current = next;
      try { localStorage.setItem(storageKey, JSON.stringify(next)); } catch { /* Keep state in memory if browser storage is blocked. */ }
      return next;
    });
  }, [storageKey]);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      try {
        const remote = await getResidentState(module);
        if (!active) return;
        if (dirty.current) {
          await saveResidentState(module, latest.current);
        } else if (remote.value !== null && remote.value !== undefined) {
          latest.current = remote.value;
          setValueRaw(remote.value);
          try { localStorage.setItem(storageKey, JSON.stringify(remote.value)); } catch { /* Backend remains authoritative for this visit. */ }
        } else {
          await saveResidentState(module, latest.current);
        }
        if (active) setApiStatus('connected');
      } catch {
        if (active) setApiStatus('offline');
      } finally {
        if (active) setReady(true);
      }
    }
    hydrate();
    return () => { active = false; };
  }, [module, storageKey]);

  useEffect(() => {
    if (!ready) return;
    try { localStorage.setItem(storageKey, JSON.stringify(value)); } catch { /* Keep state in memory if browser storage is blocked. */ }
    let active = true;
    saveResidentState(module, value).then(() => { if (active) setApiStatus('connected'); }).catch(() => { if (active) setApiStatus('offline'); });
    return () => { active = false; };
  }, [module, storageKey, value, ready]);

  return [value, setValue, apiStatus];
}
