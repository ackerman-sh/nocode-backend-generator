import { useCallback, useMemo, useState } from 'react';

const DEFAULT_LAYOUT = {
  explorerVisible: true,
  inspectorVisible: true,
  focusMode: false,
  inspectMode: false,
  activeSidebarSection: 'explorer',
  activeRightSection: 'inspector',
  previewMode: 'auto',
  explorerSections: {
    search: true,
    files: true,
    nodes: true,
    artifacts: true,
    palette: false,
  },
};

function readStoredValue(storageKey) {
  if (typeof window === 'undefined') {
    return DEFAULT_LAYOUT;
  }

  try {
    const rawValue = window.localStorage.getItem(storageKey);
    if (!rawValue) {
      return DEFAULT_LAYOUT;
    }
    return {
      ...DEFAULT_LAYOUT,
      ...JSON.parse(rawValue),
      explorerSections: {
        ...DEFAULT_LAYOUT.explorerSections,
        ...(JSON.parse(rawValue).explorerSections || {}),
      },
    };
  } catch (error) {
    return DEFAULT_LAYOUT;
  }
}

export default function useWorkbenchLayout(storageKey) {
  const [layout, setLayout] = useState(() => readStoredValue(storageKey));

  const updateLayout = useCallback((updater) => {
    setLayout((currentLayout) => {
      const nextLayout = typeof updater === 'function' ? updater(currentLayout) : updater;
      if (typeof window !== 'undefined') {
        window.localStorage.setItem(storageKey, JSON.stringify(nextLayout));
      }
      return nextLayout;
    });
  }, [storageKey]);

  const helpers = useMemo(() => ({
    setSectionOpen(sectionKey, isOpen) {
      updateLayout((currentLayout) => ({
        ...currentLayout,
        explorerSections: {
          ...currentLayout.explorerSections,
          [sectionKey]: isOpen,
        },
      }));
    },
    toggleSection(sectionKey) {
      updateLayout((currentLayout) => ({
        ...currentLayout,
        explorerSections: {
          ...currentLayout.explorerSections,
          [sectionKey]: !currentLayout.explorerSections[sectionKey],
        },
      }));
    },
    setFlag(flagKey, value) {
      updateLayout((currentLayout) => ({
        ...currentLayout,
        [flagKey]: value,
      }));
    },
  }), [updateLayout]);

  return [layout, updateLayout, helpers];
}
