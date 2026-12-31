import { useCallback, useMemo, useRef, useState } from 'react';

function cloneState(value) {
  return JSON.parse(JSON.stringify(value));
}

export default function useHistoryState(initialState, options = {}) {
  const { limit = 80 } = options;
  const [present, setPresent] = useState(() => cloneState(initialState));
  const [past, setPast] = useState([]);
  const [future, setFuture] = useState([]);
  const presentRef = useRef(present);

  const updatePresent = useCallback((nextState) => {
    presentRef.current = nextState;
    setPresent(nextState);
  }, []);

  const replaceState = useCallback((nextState) => {
    const cloned = cloneState(nextState);
    setPast([]);
    setFuture([]);
    updatePresent(cloned);
  }, [updatePresent]);

  const setState = useCallback((nextStateOrUpdater, config = {}) => {
    const { track = true } = config;
    const currentState = presentRef.current;
    const nextState = typeof nextStateOrUpdater === 'function'
      ? nextStateOrUpdater(cloneState(currentState))
      : nextStateOrUpdater;
    const clonedNextState = cloneState(nextState);

    if (JSON.stringify(currentState) === JSON.stringify(clonedNextState)) {
      return;
    }

    if (track) {
      setPast((currentPast) => [...currentPast.slice(-(limit - 1)), cloneState(currentState)]);
      setFuture([]);
    }

    updatePresent(clonedNextState);
  }, [limit, updatePresent]);

  const undo = useCallback(() => {
    setPast((currentPast) => {
      if (currentPast.length === 0) {
        return currentPast;
      }
      const previous = currentPast[currentPast.length - 1];
      setFuture((currentFuture) => [cloneState(presentRef.current), ...currentFuture]);
      updatePresent(cloneState(previous));
      return currentPast.slice(0, -1);
    });
  }, [updatePresent]);

  const redo = useCallback(() => {
    setFuture((currentFuture) => {
      if (currentFuture.length === 0) {
        return currentFuture;
      }
      const next = currentFuture[0];
      setPast((currentPast) => [...currentPast.slice(-(limit - 1)), cloneState(presentRef.current)]);
      updatePresent(cloneState(next));
      return currentFuture.slice(1);
    });
  }, [limit, updatePresent]);

  const controls = useMemo(() => ({
    canUndo: past.length > 0,
    canRedo: future.length > 0,
    undo,
    redo,
    replaceState,
    setState,
  }), [future.length, past.length, redo, replaceState, setState, undo]);

  return [present, setState, controls];
}
