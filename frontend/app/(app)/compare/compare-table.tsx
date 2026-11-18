"use client";

// Bảng số liệu trang So sánh: tô màu theo mức chê, đánh dấu ô khác mức chung một cách chắc chắn, bấm tiêu đề cột để xếp hạng.
import type { Compare } from "@/lib/api";
import { ASPECT_LABEL, formatNum } from "@/lib/labels";
import { wilson } from "@/lib/stats";
import { useMemo, useState } from "react";

export type Rate = { mentions: number; negative_rate: number | null };
export const MIN_MENTIONS = 3; // ít lượt nhắc quá thì tỉ lệ không đáng tin, không tô màu

export const ci = (r: Rate) => wilson(Math.round((r.negative_rate ?? 0) * r.mentions), r.mentions); // khoảng tin cậy 95% của tỉ lệ chê
export const ciText = (r: Rate) => ci(r).map((x) => formatNum(x * 100, 0)).join("–") + "%";
// khác mức chung một cách chắc chắn: cả khoảng tin cậy nằm về một phía của mức chung, không chỉ con số cao hơn
export const surelyWorse = (r: Rate, base: number) => r.mentions > 0 && ci(r)[0] > base;
const surelyBetter = (r: Rate, base: number) => r.mentions > 0 && ci(r)[1] < base;

// nền nhạt hơn thang của biểu đồ để chữ nhỏ trong ô vẫn đọc rõ (tương phản từ 7:1)
const TINTS = [
  { max: 25, bg: "#fcefeb", label: "Dưới 25%" },
  { max: 50, bg: "#f5cdc4", label: "25–50%" },
  { max: 75, bg: "#eeb0a4", label: "50–75%" },
  { max: 101, bg: "#e08a7c", label: "Từ 75%" },
];
const tint = (pct: number) => TINTS.find((t) => pct < t.max)!.bg;

type Store = Compare["stores"][number];
type SortKey = "name" | "mentions" | "rate" | string; // string: tên khía cạnh
const rateOf = (s: Store, key: SortKey) => (key === "rate" ? s.negative_rate : s.aspects[key]?.negative_rate) ?? null;

// khía cạnh đáng lo nhất của quán, xét cận dưới khoảng tin cậy: 8/13 lượt nặng hơn 3/3 lượt
function weakest(s: Store, aspects: string[]) {
  const rows = aspects.filter((a) => (s.aspects[a]?.mentions ?? 0) >= MIN_MENTIONS && (s.aspects[a].negative_rate ?? 0) > 0);
  return rows.sort((a, b) => ci(s.aspects[b])[0] - ci(s.aspects[a])[0])[0] ?? null;
}

// border-separate để bo góc ô màu nên đường kẻ hàng nằm trên từng ô; strong: hàng Mức chung
function RateCell({ r, base, strong }: { r: Rate | undefined; base?: number | null; strong?: boolean }) {
  const line = strong ? "border-t-2 border-border" : "border-t border-rule";
  if (!r?.mentions) return <td className={`${line} px-2 py-1.5 text-right text-muted`}>—</td>;
  const pct = (r.negative_rate ?? 0) * 100;
  const thin = r.mentions < MIN_MENTIONS;
  const worse = !thin && base != null && surelyWorse(r, base);
  const better = !thin && base != null && surelyBetter(r, base);
  const note = `Khoảng tin cậy 95%: ${ciText(r)}${base != null ? `. Mức chung ${formatNum(base * 100, 0)}%` : ""}`;
  return (
    <td className={`${line} px-1 py-1 text-right align-top`}>
      <div title={thin ? "Quá ít lượt nhắc, tỉ lệ chưa đáng tin" : note} style={thin ? undefined : { background: tint(pct) }}
        className={`rounded-md px-2 py-1.5 ${thin ? "text-muted" : "text-ink"}`}>
        <span className={`text-[15px] leading-5 whitespace-nowrap ${worse ? "font-semibold" : "font-medium"}`}>
          {worse && <span aria-label="Tệ hơn mức chung">▲ </span>}
          {better && <span aria-label="Tốt hơn mức chung">▼ </span>}
          {formatNum(pct, 0)}%
        </span>
        <span className="block text-xs">{r.mentions} lượt</span>
      </div>
    </td>
  );
}

export function CompareTable({ data, aspects, onSelect }: { data: Compare; aspects: string[]; onSelect: (id: number) => void }) {
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "rate", desc: true });

  const rows = useMemo(() => {
    const dir = sort.desc ? -1 : 1;
    return [...data.stores].sort((a, b) => {
      if (sort.key === "name") return dir * a.name.localeCompare(b.name, "vi");
      if (sort.key === "mentions") return dir * (a.mentions - b.mentions);
      const [x, y] = [rateOf(a, sort.key), rateOf(b, sort.key)];
      if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1; // quán chưa có số luôn nằm cuối
      return dir * (x - y);
    });
  }, [data.stores, sort]);

  const head = (key: SortKey, label: string, align = "text-right") => {
    const on = sort.key === key;
    return (
      <th key={key} scope="col" aria-sort={on ? (sort.desc ? "descending" : "ascending") : "none"}
        className={`px-2 py-1 font-normal whitespace-nowrap ${align} ${key === "name" ? "sticky left-0 z-10 border-r border-rule bg-surface pl-4" : ""}`}>
        <button type="button" onClick={() => setSort({ key, desc: on ? !sort.desc : key !== "name" })}
          className={`tap cursor-pointer hover:text-ink ${on ? "font-medium text-ink" : ""}`}>
          {label}<span aria-hidden className={`ml-1 ${on ? "" : "invisible"}`}>{sort.desc ? "↓" : "↑"}</span>
        </button>
      </th>
    );
  };

  return (
    <>
      <div className="overflow-x-auto rounded-lg border border-border">
        <table className="num w-full min-w-[820px] border-separate border-spacing-0 text-sm">
          <caption className="sr-only">Tỉ lệ chê của từng chi nhánh theo khía cạnh. Bấm tiêu đề cột để sắp xếp.</caption>
          <thead className="text-xs text-muted">
            <tr>
              {head("name", "Chi nhánh", "text-left")}
              {head("mentions", "Đánh giá")}
              {head("rate", "Tiêu cực")}
              <th scope="col" className="px-2 py-1 text-left font-normal whitespace-nowrap">Cần chú ý</th>
              {aspects.map((a) => head(a, ASPECT_LABEL[a]))}
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => {
              const weak = weakest(s, aspects);
              return (
                <tr key={s.id}>
                  <th scope="row" className="sticky left-0 z-10 max-w-52 border-t border-r border-rule bg-surface py-2 pr-2 pl-4 text-left font-medium">
                    <button className="tap cursor-pointer text-left hover:underline" onClick={() => onSelect(s.id)} title="Chọn chi nhánh này ở thanh trên">
                      {s.name}
                    </button>
                  </th>
                  <td className="border-t border-rule px-2 py-2 text-right">{s.mentions}</td>
                  <RateCell r={s} base={data.overall.negative_rate} />
                  <td className="border-t border-rule px-2 py-2 whitespace-nowrap">
                    {weak ? <>{ASPECT_LABEL[weak]} <span className="text-muted">{formatNum((s.aspects[weak].negative_rate ?? 0) * 100, 0)}%</span></> : <span className="text-muted">—</span>}
                  </td>
                  {aspects.map((a) => <RateCell key={a} r={s.aspects[a]} base={data.overall.aspects[a]?.negative_rate} />)}
                </tr>
              );
            })}
          </tbody>
          <tfoot className="bg-raised">
            <tr>
              <th scope="row" className="sticky left-0 z-10 border-t-2 border-r border-border bg-raised py-2 pr-2 pl-4 text-left font-medium">Mức chung</th>
              <td className="border-t-2 border-border px-2 py-2 text-right">{data.overall.mentions}</td>
              <RateCell r={data.overall} strong />
              <td className="border-t-2 border-border" />
              {aspects.map((a) => <RateCell key={a} r={data.overall.aspects[a]} strong />)}
            </tr>
          </tfoot>
        </table>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
        <span className="flex items-center gap-1.5">
          Tỉ lệ chê:
          {TINTS.map((t) => (
            <span key={t.bg} className="flex items-center gap-1"><i aria-hidden className="size-3 rounded-sm ring-1 ring-border" style={{ background: t.bg }} />{t.label}</span>
          ))}
        </span>
        <span>▲ chắc chắn tệ hơn mức chung, ▼ chắc chắn tốt hơn (theo khoảng tin cậy 95%)</span>
        <span>Không tô màu: dưới {MIN_MENTIONS} lượt nhắc</span>
      </div>
    </>
  );
}
