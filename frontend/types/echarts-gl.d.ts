// echarts-gl không kèm kiểu TypeScript: chỉ khai báo phần dự án dùng
declare module "echarts-gl/charts" {
  export const Bar3DChart: Exclude<Parameters<typeof import("echarts/core").use>[0], unknown[]>;
}
declare module "echarts-gl/components" {
  export const Grid3DComponent: Exclude<Parameters<typeof import("echarts/core").use>[0], unknown[]>;
}
