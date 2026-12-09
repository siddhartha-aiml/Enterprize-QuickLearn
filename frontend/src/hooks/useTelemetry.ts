"use client";

import { useCallback, useEffect, useRef } from "react";
import { sendEventsBatch } from "@/lib/api";
import type { EventBatchResponse, EventType, InteractionEvent } from "@/types/pulse";

interface UseTelemetryOptions {
  profileId: string | null;
  enabled: boolean;
  onBatchResponse?: (resp: EventBatchResponse) => void;
}

/**
 * Tracks viewport impressions and dwell time via IntersectionObserver (threshold 0.6),
 * batches events, and flushes to /api/v1/events/batch every 5 seconds or on page hide.
 */
export function useTelemetry({ profileId, enabled, onBatchResponse }: UseTelemetryOptions) {
  const queueRef = useRef<InteractionEvent[]>([]);
  const visibleSinceRef = useRef<Map<string, number>>(new Map());
  const impressedRef = useRef<Set<string>>(new Set());
  const elementMapRef = useRef<Map<Element, string>>(new Map());
  const observerRef = useRef<IntersectionObserver | null>(null);
  const profileIdRef = useRef<string | null>(profileId);
  const onBatchRespRef = useRef(onBatchResponse);

  profileIdRef.current = profileId;
  onBatchRespRef.current = onBatchResponse;

  const enqueueEvent = useCallback(
    (postId: string, eventType: EventType, valueNumeric?: number) => {
      if (!profileIdRef.current) return;
      queueRef.current.push({
        post_id: postId,
        event_type: eventType,
        ...(valueNumeric !== undefined ? { value_numeric: valueNumeric } : {}),
      });
    },
    []
  );

  const finalizeActiveDwells = useCallback(() => {
    const now = performance.now();
    visibleSinceRef.current.forEach((startedAt, postId) => {
      const elapsedMs = Math.round(now - startedAt);
      if (elapsedMs >= 1000) {
        enqueueEvent(postId, "dwell", elapsedMs);
      }
      visibleSinceRef.current.set(postId, now);
    });
  }, [enqueueEvent]);

  const flush = useCallback(
    async (keepalive = false) => {
      const pid = profileIdRef.current;
      if (!pid) return;
      if (keepalive) {
        finalizeActiveDwells();
      }
      if (queueRef.current.length === 0) return;

      const batch = queueRef.current.splice(0, queueRef.current.length);
      try {
        const resp = await sendEventsBatch(pid, batch, keepalive);
        if (resp && onBatchRespRef.current) {
          onBatchRespRef.current(resp);
        }
      } catch {
        // Re-queue dropped events if we are not tearing down the page
        if (!keepalive) {
          queueRef.current.unshift(...batch.slice(0, 100));
        }
      }
    },
    [finalizeActiveDwells]
  );

  const trackImmediate = useCallback(
    (postId: string, eventType: EventType, valueNumeric?: number) => {
      enqueueEvent(postId, eventType, valueNumeric);
      void flush(false);
    },
    [enqueueEvent, flush]
  );

  useEffect(() => {
    if (!enabled || !profileId) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const now = performance.now();
        for (const entry of entries) {
          const postId = elementMapRef.current.get(entry.target);
          if (!postId) continue;

          if (entry.isIntersecting && entry.intersectionRatio >= 0.6) {
            if (!impressedRef.current.has(postId)) {
              impressedRef.current.add(postId);
              enqueueEvent(postId, "impression");
            }
            if (!visibleSinceRef.current.has(postId)) {
              visibleSinceRef.current.set(postId, now);
            }
          } else {
            const startedAt = visibleSinceRef.current.get(postId);
            if (startedAt !== undefined) {
              const elapsedMs = Math.round(now - startedAt);
              visibleSinceRef.current.delete(postId);
              if (elapsedMs >= 1000) {
                enqueueEvent(postId, "dwell", elapsedMs);
              }
            }
          }
        }
      },
      { threshold: [0.6] }
    );

    observerRef.current = observer;
    elementMapRef.current.forEach((_, el) => observer.observe(el));

    const timer = window.setInterval(() => {
      void flush(false);
    }, 5000);

    const handleVisibilityChange = () => {
      if (document.visibilityState === "hidden") {
        void flush(true);
      }
    };
    const handlePageHide = () => {
      void flush(true);
    };

    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("pagehide", handlePageHide);

    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.removeEventListener("pagehide", handlePageHide);
      observer.disconnect();
      observerRef.current = null;
    };
  }, [enabled, profileId, enqueueEvent, flush]);

  const registerPostElement = useCallback((postId: string, el: HTMLElement | null) => {
    // Clean up any existing mapping for this postId
    elementMapRef.current.forEach((mappedPostId, mappedEl) => {
      if (mappedPostId === postId && mappedEl !== el) {
        observerRef.current?.unobserve(mappedEl);
        elementMapRef.current.delete(mappedEl);
      }
    });

    if (el) {
      elementMapRef.current.set(el, postId);
      observerRef.current?.observe(el);
    }
  }, []);

  return {
    enqueueEvent,
    trackImmediate,
    registerPostElement,
    flush,
  };
}
