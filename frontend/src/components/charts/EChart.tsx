import { BarChart, GraphChart, LineChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { LabelLayout } from "echarts/features";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";

echarts.use([
  BarChart,
  LineChart,
  GraphChart,
  GridComponent,
  TooltipComponent,
  LabelLayout,
  CanvasRenderer,
]);

export default function EChart({
  option,
  label,
  className,
  onSelect,
}: {
  option: echarts.EChartsCoreOption;
  label: string;
  className?: string;
  /** Id of the clicked data item, or null when the background is clicked. */
  onSelect?: (id: string | null) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  const select = useRef(onSelect);

  useEffect(() => {
    select.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    if (!host.current) return;
    const instance = echarts.init(host.current);
    chart.current = instance;
    instance.on("click", (params) => {
      if (params.dataType === "edge") return;
      const id = (params.data as { id?: string } | undefined)?.id;
      if (id) select.current?.(id);
    });
    instance.getZr().on("click", (event) => {
      if (!event.target) select.current?.(null);
    });
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(host.current);
    return () => {
      observer.disconnect();
      instance.dispose();
      chart.current = null;
    };
  }, []);

  useEffect(() => {
    chart.current?.setOption(option);
  }, [option]);

  return <div ref={host} role="img" aria-label={label} className={className} />;
}
