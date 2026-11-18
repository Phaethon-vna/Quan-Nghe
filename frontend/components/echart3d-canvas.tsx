"use client";

// Phần WebGL của biểu đồ 3D, nạp riêng qua next/dynamic (echarts-gl nặng): chỉ tải khi biểu đồ sắp hiện trên màn hình.
import { Bar3DChart } from "echarts-gl/charts";
import { Grid3DComponent } from "echarts-gl/components";
import { TooltipComponent, VisualMapComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";
import type { EOption } from "./echart";

echarts.use([Bar3DChart, Grid3DComponent, TooltipComponent, VisualMapComponent, CanvasRenderer]);

type Scene = EOption & {
  grid3D: { viewControl: { alpha: number; beta: number; distance: number; [k: string]: unknown }; axisLabel: { textStyle: object } };
  series: { data: { value: number[] }[] }[];
};

// cột bắt đầu từ mặt đất, góc nhìn lệch đi một chút: lần đầu hiện ra cột mọc lên và khung hình xoay về đúng góc
const introFrame = (o: Scene): Scene => ({
  ...o,
  grid3D: { ...o.grid3D, viewControl: { ...o.grid3D.viewControl, alpha: o.grid3D.viewControl.alpha + 14, beta: o.grid3D.viewControl.beta - 36 } },
  series: o.series.map((s) => ({ ...s, data: s.data.map((d) => ({ ...d, value: [d.value[0], d.value[1], 0, ...d.value.slice(3)] })) })),
});

export default function EChart3DCanvas({ option, label, onClick, onFail }: {
  option: EOption; label: string; onClick?: (p: { data: { value: number[] } }) => void; onFail: () => void;
}) {
  const el = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  const played = useRef(false);
  const click = useRef(onClick);
  click.current = onClick;

  useEffect(() => {
    const node = el.current!;
    // OrbitControl của echarts-gl chặn con lăn và thao tác vuốt: giữ lại để trang vẫn cuộn được khi con trỏ nằm trên biểu đồ
    const pass = (e: Event) => e.stopPropagation();
    const coarse = matchMedia("(pointer: coarse)").matches;
    const blocked = coarse ? ["wheel", "mousewheel", "touchstart", "touchmove", "touchend"] : ["wheel", "mousewheel"];
    blocked.forEach((t) => node.addEventListener(t, pass, { capture: true, passive: true }));
    let ro: ResizeObserver | undefined;
    try {
      const c = echarts.init(node, null, { renderer: "canvas" });
      chart.current = c;
      c.on("click", (p) => click.current?.(p as unknown as { data: { value: number[] } }));
      // khung về 0 khi biểu đồ vừa bị gỡ khỏi trang (chuyển trang, bấm 2D): echarts-gl báo lỗi nếu tạo texture rộng 0
      ro = new ResizeObserver(([e]) => { if (e.contentRect.width > 0 && e.contentRect.height > 0) c.resize(); });
      ro.observe(node);
    } catch {
      onFail(); // máy không tạo được ngữ cảnh WebGL: chuyển về bản 2D
    }
    return () => {
      blocked.forEach((t) => node.removeEventListener(t, pass, { capture: true }));
      ro?.disconnect();
      chart.current?.dispose();
      chart.current = null;
    };
  }, [onFail]);

  useEffect(() => {
    const c = chart.current;
    if (!c) return;
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const coarse = matchMedia("(pointer: coarse)").matches;
    const font = getComputedStyle(document.body).fontFamily;
    const base = option as Scene;
    const scene: Scene = {
      ...base,
      animation: !reduce,
      grid3D: {
        ...base.grid3D,
        axisLabel: { ...base.grid3D.axisLabel, textStyle: { ...base.grid3D.axisLabel.textStyle, fontFamily: font } },
        // điện thoại không kéo xoay được (nhường thao tác vuốt để cuộn trang) nên tự quay chậm
        viewControl: {
          ...base.grid3D.viewControl, animation: !reduce, autoRotate: coarse && !reduce, autoRotateSpeed: 5,
          // khung hẹp (điện thoại): lùi máy quay để tên trục hai bên không bị cắt
          distance: base.grid3D.viewControl.distance * (el.current!.clientWidth < 520 ? 1.7 : 1),
        },
      },
    };
    if (played.current || reduce) {
      c.setOption(scene, { notMerge: true });
      return;
    }
    played.current = true;
    c.setOption(introFrame(scene), { notMerge: true });
    const t = setTimeout(() => chart.current?.setOption(scene), 150);
    return () => clearTimeout(t);
  }, [option]);

  return <div ref={el} role="img" aria-label={label} className="h-full w-full" />;
}
