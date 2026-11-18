// Độ chắc chắn của các con số trên dashboard: tỉ lệ trên ít lượt nhắc, chênh lệch giữa hai kỳ có thể chỉ do ngẫu nhiên.
const Z95 = 1.96;

/** Khoảng tin cậy 95% Wilson của tỉ lệ k/n, đúng cả khi n nhỏ hay tỉ lệ sát 0% và 100% (khác p ± 1,96 × sai số chuẩn). */
export function wilson(k: number, n: number): [number, number] {
  if (!n) return [0, 1];
  const p = k / n, z2 = Z95 * Z95, d = 1 + z2 / n;
  const center = (p + z2 / (2 * n)) / d;
  const half = (Z95 / d) * Math.sqrt((p * (1 - p)) / n + z2 / (4 * n * n));
  return [Math.max(0, center - half), Math.min(1, center + half)];
}

/** Hai tỉ lệ k1/n1, k2/n2 khác nhau rõ (kiểm định hai tỉ lệ, 95%)? Cùng công thức anomaly.z_score ở backend. */
export function propsDiffer(k1: number, n1: number, k2: number, n2: number): boolean {
  if (!n1 || !n2) return false;
  const p = (k1 + k2) / (n1 + n2);
  if (p === 0 || p === 1) return false;
  return Math.abs(k1 / n1 - k2 / n2) / Math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) >= Z95;
}

/** Điểm sao trung bình hai kỳ khác nhau rõ? dist: số lượt 1..5 sao. Welch, dùng ngưỡng phân phối chuẩn
 *  (shortcut: hơi dễ dãi khi mỗi kỳ dưới ~30 lượt chấm; cần chặt hơn thì dùng ngưỡng Student t theo bậc tự do). */
export function meansDiffer(a: number[], b: number[]): boolean {
  const stat = (dist: number[]) => {
    const n = dist.reduce((s, c) => s + c, 0);
    const mean = dist.reduce((s, c, i) => s + c * (i + 1), 0) / n;
    const variance = dist.reduce((s, c, i) => s + c * (i + 1 - mean) ** 2, 0) / (n - 1);
    return { n, mean, variance };
  };
  const x = stat(a), y = stat(b);
  if (x.n < 2 || y.n < 2) return false;
  const se = Math.sqrt(x.variance / x.n + y.variance / y.n);
  return se === 0 ? x.mean !== y.mean : Math.abs(x.mean - y.mean) / se >= Z95;
}

/**
 * Radar vẽ ô trống thành điểm ở tâm, trông như 0%. Thay ô trống bằng điểm nằm đúng trên đoạn thẳng nối hai trục có số liền kề,
 * nên hình đi thẳng qua trục thiếu mà không tạo đỉnh mới. null: dưới 3 trục có số, hoặc khoảng trống quá nửa vòng nên không thành hình kín.
 */
export function bridgeGaps(values: (number | null)[]): number[] | null {
  const n = values.length;
  const known = values.flatMap((v, i) => (v === null ? [] : [i]));
  if (known.length < 3 || known.some((k, j) => (known[(j + 1) % known.length] - k + n) % n > n / 2)) return null;
  const angle = (i: number) => (2 * Math.PI * i) / n;
  const point = (i: number) => [values[i]! * Math.cos(angle(i)), values[i]! * Math.sin(angle(i))];
  return values.map((v, i) => {
    if (v !== null) return v;
    const [P, Q] = [point(known.findLast((k) => k < i) ?? known[known.length - 1]), point(known.find((k) => k > i) ?? known[0])];
    const [ex, ey] = [Q[0] - P[0], Q[1] - P[1]];
    const cross = Math.cos(angle(i)) * ey - Math.sin(angle(i)) * ex; // tia từ tâm cắt đoạn PQ
    return cross === 0 ? 0 : Math.max(0, (P[0] * ey - P[1] * ex) / cross);
  });
}
