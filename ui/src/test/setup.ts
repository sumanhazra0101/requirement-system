import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// React Flow measures nodes; jsdom has no layout.
class ResizeObserver { observe() {} unobserve() {} disconnect() {} }
globalThis.ResizeObserver = ResizeObserver as unknown as typeof globalThis.ResizeObserver;
class DOMMatrixReadOnly { m22 = 1; constructor() {} }
(globalThis as Record<string, unknown>).DOMMatrixReadOnly ??= DOMMatrixReadOnly;
