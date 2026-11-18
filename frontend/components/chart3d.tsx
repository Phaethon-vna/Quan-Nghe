"use client";

// Khung chung của biểu đồ 3D: nút chuyển 3D/2D, chỉ nạp WebGL khi biểu đồ sắp hiện, máy không có WebGL thì dùng bản 2D.
// Bản 2D luôn có sẵn: 3D để thấy toàn cảnh, 2D để đọc đúng từng số.
import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { AXIS_TEXT, type EOption } from "./echart";

const Canvas = dynamic(() => import("./echart3d-canvas"), {
  ssr: false,
  loading: () => <div className="h-full animate-pulse rounded-md bg-raised" />,
});

// thang một màu đỏ theo tỉ lệ chê (%), dùng chung cho bản 2D và 3D; mức đậm dùng chữ trắng
export const LEVELS = [
  { min: 0, max: 25, bg: "#f6e0da", ink: "#2b3140", label: "dưới 25%" },
  { min: 25, max: 50, bg: "#e9a99e", ink: "#2b3140", label: "25–50%" },
  { min: 50, max: 75, bg: "#c8584a", ink: "#ffffff", label: "50–75%" },
  { min: 75, max: 101, bg: "#8f241b", ink: "#ffffff", label: "từ 75%" },
];
export const LEVEL_PIECES = LEVELS.map((l) => ({ gte: l.min, lt: l.max, color: l.bg, label: l.label }));
// cột 3D được chiếu sáng nên màu nhạt đi: dùng thang đậm hơn cùng các mốc
const PIECES_3D = ["#f0a48f", "#e0634c", "#bf2f22", "#7c1710"].map((color, i) => ({ ...LEVEL_PIECES[i], color }));

/** Chú giải màu theo tỉ lệ chê. dimension: vị trí của tỉ lệ trong value của mỗi cột. */
export const levelLegend = (dimension: number, extra: object[] = [], pieces: object[] = LEVEL_PIECES) => ({
  type: "piecewise", orient: "horizontal", left: "center", bottom: 0, itemWidth: 14, itemHeight: 10, textStyle: AXIS_TEXT,
  dimension, pieces: [...extra, ...pieces],
});
export const levelLegend3D = (dimension: number, extra: object[] = []) => levelLegend(dimension, extra, PIECES_3D);

/** Khung 3D: mặt đất cùng màu nền trang, nắng chiếu xiên có bóng đổ, khử răng cưa. Tắt thu phóng để con lăn vẫn cuộn trang. */
export const scene3D = (boxWidth: number, boxDepth: number, zoom = 1) => ({
  boxWidth, boxDepth, boxHeight: 58, top: -24, bottom: 26,
  axisLine: { lineStyle: { color: "#a9a7a1" } }, axisTick: { show: false },
  axisLabel: { interval: 0, textStyle: { color: "#131416", fontSize: 13 } },
  axisPointer: { show: false },
  splitLine: { lineStyle: { color: "#e6e4df" } }, splitArea: { show: false },
  light: { main: { intensity: 1.05, shadow: true, shadowQuality: "high", alpha: 52, beta: 28 }, ambient: { intensity: 0.32 } },
  groundPlane: { show: true, color: "#f4f3f0" },
  postEffect: { enable: true, SSAO: { enable: true, radius: 3, intensity: 1.1, quality: "medium" } },
  temporalSuperSampling: { enable: true },
  viewControl: {
    projection: "perspective", alpha: 24, beta: 36, distance: (boxWidth + boxDepth) * 1.02 * zoom, minAlpha: 14, maxAlpha: 75,
    zoomSensitivity: 0, panSensitivity: 0, damping: 0.85, animationDurationUpdate: 1300, animationEasingUpdate: "cubicOut",
  },
});

/** Cột 3D bo cạnh, chất liệu mờ; rê chuột vào cột nào thì cột đó sẫm lại. */
export const BAR3D = {
  type: "bar3D", shading: "realistic", realisticMaterial: { roughness: 0.55, metalness: 0 },
  bevelSize: 0.28, bevelSmoothness: 3, animationDurationUpdate: 1100, animationEasingUpdate: "cubicOut",
  emphasis: { label: { show: false }, itemStyle: { color: "#131416" } },
};

export function Chart3D({ option, height, label, flat, onClick }: {
  option: EOption; height: number; label: string; flat: React.ReactNode; onClick?: (p: { data: { value: number[] } }) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const [webgl, setWebgl] = useState(true);
  const [mode, setMode] = useState<"3d" | "2d">("3d");
  const [near, setNear] = useState(false);
  const fail = useCallback(() => setWebgl(false), []);

  useEffect(() => {
    const gl = document.createElement("canvas").getContext("webgl");
    if (!gl) setWebgl(false);
    if (box.current!.clientWidth < 520) setMode("2d"); // màn hình điện thoại: tên trục 3D chồng lên nhau, mở bản 2D trước
    gl?.getExtension("WEBGL_lose_context")?.loseContext(); // chỉ để thử: trình duyệt giới hạn số ngữ cảnh WebGL
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setNear(true); io.disconnect(); } }, { rootMargin: "200px" });
    io.observe(box.current!);
    return () => io.disconnect();
  }, []);

  const show3d = webgl && mode === "3d";
  return (
    <div ref={box}>
      {webgl && (
        <div className="mb-1 flex items-center justify-between gap-3">
          <p className="text-xs text-muted">
            {show3d && <><span className="[@media(pointer:coarse)]:hidden">Kéo để xoay, rê chuột lên cột để xem số.</span>
              <span className="hidden [@media(pointer:coarse)]:inline">Chọn 2D để đọc từng số.</span></>}
          </p>
          <div role="group" aria-label="Kiểu xem biểu đồ" className="flex shrink-0 rounded-md bg-raised p-0.5 ring-1 ring-border">
            {(["3d", "2d"] as const).map((m) => (
              <button key={m} type="button" aria-pressed={mode === m} onClick={() => setMode(m)}
                className={`h-9 min-w-11 cursor-pointer rounded-sm px-2.5 text-[13px] md:h-7 ${mode === m ? "bg-surface font-medium text-ink ring-1 ring-border" : "text-muted hover:text-ink"}`}>
                {m.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      )}
      {show3d ? <div style={{ height }}>{near && <Canvas option={option} label={label} onClick={onClick} onFail={fail} />}</div> : flat}
    </div>
  );
}
