import { useEffect, useMemo, useState } from "react";
import {
  App,
  Button,
  Card,
  Checkbox,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tabs,
  Tag,
  Typography,
  Upload,
} from "antd";
import {
  FileTextOutlined,
  PlusOutlined,
  ReloadOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api";
import type { Episode, Series } from "../types";
import { episodeStatusMeta, formatDate, statusMeta } from "../ui";

const RUNNING_STATUSES = [
  "SCRIPTING",
  "STORYBOARDING",
  "VOICING",
  "ALIGNING",
  "RENDERING",
];

type PageTab = "videos" | "series";

export default function EpisodesPage() {
  const { message } = App.useApp();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab: PageTab =
    searchParams.get("tab") === "series" ? "series" : "videos";
  const setActiveTab = (key: string) => {
    setSearchParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (key === "videos") next.delete("tab");
        else next.set("tab", key);
        return next;
      },
      { replace: true },
    );
  };

  const [episodes, setEpisodes] = useState<Episode[]>([]);
  const [series, setSeries] = useState<Series[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>();
  const [seriesOpen, setSeriesOpen] = useState(false);
  const [articleOpen, setArticleOpen] = useState(false);
  const [importing, setImporting] = useState(false);
  const [assignEpisode, setAssignEpisode] = useState<Episode | null>(null);
  const [seriesForm] = Form.useForm();
  const [articleForm] = Form.useForm();
  const [assignForm] = Form.useForm();

  const seriesById = useMemo(
    () => new Map(series.map((item) => [item.id, item])),
    [series],
  );
  const filteredEpisodes = useMemo(
    () =>
      statusFilter
        ? episodes.filter((episode) => episode.status === statusFilter)
        : episodes,
    [episodes, statusFilter],
  );

  const load = async () => {
    setLoading(true);
    try {
      const [episodeData, seriesData] = await Promise.all([
        api.listEpisodes(),
        api.listSeries(),
      ]);
      setEpisodes(episodeData);
      setSeries(seriesData);
    } catch (error) {
      message.error(String(error));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openSeriesModal = () => {
    seriesForm.resetFields();
    seriesForm.setFieldsValue({ character_pack_id: "roxy" });
    setSeriesOpen(true);
  };

  const createSeries = async () => {
    let values: Record<string, any>;
    try {
      values = await seriesForm.validateFields();
    } catch {
      return;
    }
    const labels = String(values.section_labels ?? "")
      .split(/[,，]/)
      .map((item: string) => item.trim())
      .filter(Boolean);
    try {
      await api.createSeries({
        name: values.name,
        section_labels: labels,
        character_pack_id: values.character_pack_id || "roxy",
        watermark: values.watermark || "",
        episode_ids: values.episode_ids,
      });
      message.success(`系列已创建，包含 ${values.episode_ids.length} 个视频`);
      setSeriesOpen(false);
      seriesForm.resetFields();
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const openAssignModal = (episode: Episode) => {
    assignForm.resetFields();
    assignForm.setFieldsValue({ series_id: episode.series_id ?? undefined });
    setAssignEpisode(episode);
  };

  const saveAssign = async () => {
    if (!assignEpisode) return;
    let values: { series_id?: string };
    try {
      values = await assignForm.validateFields();
    } catch {
      return;
    }
    const nextSeriesId = values.series_id ?? null;
    const oldSeries = assignEpisode.series_id
      ? seriesById.get(assignEpisode.series_id)
      : undefined;
    const dissolvesOld =
      Boolean(oldSeries) &&
      nextSeriesId !== assignEpisode.series_id &&
      (oldSeries?.episode_count ?? 0) <= 1;
    try {
      await api.updateEpisode(assignEpisode.id, { series_id: nextSeriesId });
      if (nextSeriesId) {
        const target = seriesById.get(nextSeriesId);
        message.success(
          `已加入系列「${target?.name ?? nextSeriesId}」${
            dissolvesOld && oldSeries ? `，空系列「${oldSeries.name}」已移除` : ""
          }`,
        );
      } else if (dissolvesOld && oldSeries) {
        message.success(`已移出系列，「${oldSeries.name}」已无视频并移除`);
      } else {
        message.success("已移出系列");
      }
      setAssignEpisode(null);
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const deleteSeries = async (seriesId: string) => {
    try {
      await api.deleteSeries(seriesId);
      message.success("系列已删除，视频已保留为未加入系列");
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const importArticle = async () => {
    let values: Record<string, any>;
    try {
      values = await articleForm.validateFields();
    } catch {
      return;
    }
    setImporting(true);
    let createdId: string | null = null;
    try {
      const created = await api.createEpisode({
        series_id: values.series_id ?? null,
        title: values.title,
        topic: values.topic || values.title,
      });
      createdId = created.id;
      const result = await api.importArticle(created.id, {
        article: values.article,
        optimize: values.optimize,
        instructions: values.instructions || "",
      });
      message.success(
        `文稿已导入：${result.lines.length} 句，校验${result.validation.valid ? "通过" : "未通过"}`,
      );
      setArticleOpen(false);
      articleForm.resetFields();
      navigate(`/episodes/${created.id}`);
    } catch (error) {
      message.error(String(error));
      if (createdId) navigate(`/episodes/${createdId}`);
    } finally {
      setImporting(false);
    }
  };

  const videoActions = (
    <Space>
      <Select
        allowClear
        placeholder="按状态筛选"
        style={{ width: 160 }}
        value={statusFilter}
        onChange={setStatusFilter}
        options={Object.entries(statusMeta).map(([value, meta]) => ({
          value,
          label: meta.label,
        }))}
      />
      <Button icon={<ReloadOutlined />} onClick={load}>
        刷新
      </Button>
      <Button
        icon={<FileTextOutlined />}
        onClick={() => {
          articleForm.resetFields();
          articleForm.setFieldsValue({ optimize: true });
          setArticleOpen(true);
        }}
      >
        导入文稿
      </Button>
    </Space>
  );

  const seriesActions = (
    <Space>
      <Button icon={<ReloadOutlined />} onClick={load}>
        刷新
      </Button>
      <Button type="primary" icon={<PlusOutlined />} onClick={openSeriesModal}>
        新建系列
      </Button>
    </Space>
  );

  const videoColumns = [
    {
      title: "标题",
      dataIndex: "title",
      render: (title: string, row: Episode) => (
        <a onClick={() => navigate(`/episodes/${row.id}`)}>{title}</a>
      ),
    },
    {
      title: "系列",
      dataIndex: "series_id",
      width: 160,
      render: (seriesId: string | null) => {
        if (!seriesId) {
          return <Typography.Text type="secondary">未加入系列</Typography.Text>;
        }
        return (
          <Tag color="geekblue">
            {seriesById.get(seriesId)?.name ?? "未知系列"}
          </Tag>
        );
      },
    },
    {
      title: "选题",
      dataIndex: "topic",
      ellipsis: true,
    },
    {
      title: "状态",
      dataIndex: "status",
      render: (status: Episode["status"], row: Episode) => {
        const meta = episodeStatusMeta(
          status,
          row.current_node,
          Boolean(row.output_path),
        );
        return <Tag color={meta.color}>{meta.label}</Tag>;
      },
    },
    {
      title: "健康",
      dataIndex: "health",
      render: (health: string) => (
        <Tag
          color={
            health === "OK" ? "green" : health === "WARNING" ? "gold" : "red"
          }
        >
          {health}
        </Tag>
      ),
    },
    {
      title: "预估时长",
      dataIndex: "estimated_duration_s",
      render: (value: number | null, row: Episode) =>
        value ? `${value}s` : row.target_duration_s ? `${row.target_duration_s}s` : "—",
    },
    {
      title: "更新时间",
      dataIndex: "updated_at",
      render: (value: string) => formatDate(value),
    },
    {
      title: "操作",
      width: 250,
      render: (_: unknown, row: Episode) => {
        const currentSeries = row.series_id
          ? seriesById.get(row.series_id)
          : undefined;
        const deletesSeries =
          Boolean(currentSeries) && (currentSeries?.episode_count ?? 0) <= 1;
        return (
          <Space wrap>
            <Button size="small" onClick={() => navigate(`/episodes/${row.id}`)}>
              打开
            </Button>
            <Button size="small" onClick={() => openAssignModal(row)}>
              {row.series_id ? "更改系列" : "添加到系列"}
            </Button>
            {RUNNING_STATUSES.includes(row.status) ? (
              <Popconfirm
                title="取消生成？"
                description="当前步骤结束后停止，已生成文件保留。"
                okText="取消生成"
                okButtonProps={{ danger: true }}
                onConfirm={async () => {
                  try {
                    await api.action(row.id, "cancel");
                    message.success("已取消");
                    await load();
                  } catch (error) {
                    message.error(String(error));
                  }
                }}
              >
                <Button size="small" danger>
                  取消
                </Button>
              </Popconfirm>
            ) : (
              <Popconfirm
                title="删除这个视频期？"
                description={
                  deletesSeries && currentSeries
                    ? `删除数据库记录，不删除 output 文件。该视频是系列「${currentSeries.name}」的唯一视频，删除后系列也会被移除。`
                    : "删除数据库记录，不删除 output 文件。"
                }
                okText="删除"
                okButtonProps={{ danger: true }}
                onConfirm={async () => {
                  try {
                    await api.deleteEpisode(row.id);
                    message.success("已删除");
                    await load();
                  } catch (error) {
                    message.error(String(error));
                  }
                }}
              >
                <Button size="small" danger>
                  删除
                </Button>
              </Popconfirm>
            )}
          </Space>
        );
      },
    },
  ];

  const seriesColumns = [
    {
      title: "系列名",
      dataIndex: "name",
      render: (name: string) => <Typography.Text strong>{name}</Typography.Text>,
    },
    {
      title: "视频数",
      dataIndex: "episode_count",
      width: 90,
      render: (count: number) => `${count} 个`,
    },
    {
      title: "章节",
      dataIndex: "section_labels",
      render: (labels: string[]) =>
        labels?.length ? (
          <Space size={[4, 4]} wrap>
            {labels.map((label) => (
              <Tag key={label}>{label}</Tag>
            ))}
          </Space>
        ) : (
          "—"
        ),
    },
    {
      title: "角色包",
      dataIndex: "character_pack_id",
      width: 110,
    },
    {
      title: "水印",
      dataIndex: "watermark",
      width: 120,
      render: (value: string) => value || "—",
    },
    {
      title: "包含视频",
      render: (_: unknown, row: Series) => {
        const titles = episodes
          .filter((episode) => episode.series_id === row.id)
          .map((episode) => episode.title);
        if (!titles.length) return "—";
        const text = titles.join("、");
        return (
          <Typography.Paragraph
            ellipsis={{ rows: 2, tooltip: text }}
            style={{ marginBottom: 0, maxWidth: 280 }}
          >
            {text}
          </Typography.Paragraph>
        );
      },
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      render: (value: string) => formatDate(value),
    },
    {
      title: "操作",
      width: 90,
      render: (_: unknown, row: Series) => (
        <Popconfirm
          title={`删除系列「${row.name}」？`}
          description={`系列中的 ${row.episode_count} 个视频会保留，只解除系列归属。`}
          okText="删除系列"
          okButtonProps={{ danger: true }}
          onConfirm={() => deleteSeries(row.id)}
        >
          <Button size="small" danger>
            删除
          </Button>
        </Popconfirm>
      ),
    },
  ];

  return (
    <Space direction="vertical" size={18} className="page-stack">
      <div className="page-heading">
        <div>
          <Typography.Title level={2}>视频期</Typography.Title>
          <Typography.Paragraph type="secondary">
            视频与系列分开管理：视频可以独立存在，也可以选择加入一个系列；每个系列至少包含一个视频。
          </Typography.Paragraph>
        </div>
      </div>

      <Tabs
        className="detail-tabs"
        activeKey={activeTab}
        onChange={setActiveTab}
        tabBarExtraContent={activeTab === "videos" ? videoActions : seriesActions}
        items={[
          {
            key: "videos",
            label: statusFilter
              ? `视频（${filteredEpisodes.length}/${episodes.length}）`
              : `视频（${episodes.length}）`,
            children: (
              <Card>
                <Table
                  loading={loading}
                  rowKey="id"
                  dataSource={filteredEpisodes}
                  columns={videoColumns}
                  locale={{ emptyText: "还没有视频，点击右上方「导入文稿」创建。" }}
                />
              </Card>
            ),
          },
          {
            key: "series",
            label: `系列（${series.length}）`,
            children: (
              <Card>
                <Table
                  loading={loading}
                  rowKey="id"
                  dataSource={series}
                  columns={seriesColumns}
                  locale={{
                    emptyText:
                      "还没有系列。可以在「视频」页把视频添加到系列，或点击右上方「新建系列」。",
                  }}
                />
              </Card>
            ),
          },
        ]}
      />

      <Modal
        title="新建系列"
        open={seriesOpen}
        onCancel={() => setSeriesOpen(false)}
        onOk={createSeries}
        okText="创建"
      >
        <Form form={seriesForm} layout="vertical">
          <Form.Item name="name" label="系列名" rules={[{ required: true }]}>
            <Input placeholder="例如：洛琪希的 AI 科普" />
          </Form.Item>
          <Form.Item
            name="episode_ids"
            label="包含视频（至少选择 1 个）"
            rules={[
              {
                required: true,
                type: "array",
                min: 1,
                message: "请至少选择一个视频",
              },
            ]}
            extra="选中的视频会归入该系列；若原系列没有其他视频，原系列会自动移除。"
          >
            <Select
              mode="multiple"
              showSearch
              optionFilterProp="label"
              placeholder="选择要加入系列的视频"
              options={episodes.map((episode) => {
                const current = episode.series_id
                  ? seriesById.get(episode.series_id)?.name ?? "其他系列"
                  : "未加入系列";
                return {
                  value: episode.id,
                  label: `${episode.title}（${current}）`,
                };
              })}
            />
          </Form.Item>
          <Form.Item
            name="section_labels"
            label="章节（逗号分隔）"
            rules={[{ required: true }]}
          >
            <Input placeholder="问题, 概念, 解决, 结尾" />
          </Form.Item>
          <Form.Item name="character_pack_id" label="角色包" initialValue="roxy">
            <Input />
          </Form.Item>
          <Form.Item name="watermark" label="水印">
            <Input placeholder="可选" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={assignEpisode?.series_id ? "更改所属系列" : "添加到系列"}
        open={Boolean(assignEpisode)}
        onCancel={() => setAssignEpisode(null)}
        onOk={saveAssign}
        okText="保存"
      >
        <Form form={assignForm} layout="vertical">
          <Form.Item
            name="series_id"
            label={assignEpisode ? `视频「${assignEpisode.title}」所属系列` : "所属系列"}
            extra="不选择则让该视频独立存在。系列至少保留一个视频，移出最后一个视频后空系列会自动移除。"
          >
            <Select
              allowClear
              placeholder="不加入系列"
              notFoundContent="还没有系列，请先到「系列」页新建"
              options={series.map((item) => ({
                value: item.id,
                label: `${item.name}（${item.episode_count} 个视频）`,
              }))}
            />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="导入文稿生成视频期"
        open={articleOpen}
        onCancel={() => setArticleOpen(false)}
        onOk={importArticle}
        okText={importing ? "AI 理解中..." : "导入并生成脚本"}
        confirmLoading={importing}
        width={820}
        maskClosable={!importing}
      >
        <Form form={articleForm} layout="vertical">
          <Space size={16} style={{ width: "100%" }} align="start">
            <Form.Item
              name="series_id"
              label="系列（可选）"
              style={{ minWidth: 240 }}
            >
              <Select
                allowClear
                placeholder="不加入系列"
                options={series.map((item) => ({ value: item.id, label: item.name }))}
              />
            </Form.Item>
            <Form.Item
              name="title"
              label="视频标题"
              rules={[{ required: true }]}
              style={{ flex: 1 }}
            >
              <Input placeholder="例如：为什么天空是蓝色的" />
            </Form.Item>
          </Space>
          <Form.Item name="topic" label="主题/副标题">
            <Input />
          </Form.Item>
          <Form.Item
            name="article"
            label="文章正文"
            rules={[{ required: true, message: "请粘贴或上传文章" }]}
            extra="支持最多 30000 字；粘贴或上传 .txt/.md。"
          >
            <Input.TextArea
              rows={12}
              maxLength={30000}
              showCount
              placeholder="粘贴完整文章..."
            />
          </Form.Item>
          <Space wrap>
            <Upload
              accept=".txt,.md,text/plain,text/markdown"
              showUploadList={false}
              beforeUpload={(file) => {
                const reader = new FileReader();
                reader.onload = () => {
                  articleForm.setFieldValue("article", String(reader.result ?? ""));
                };
                reader.readAsText(file);
                return false;
              }}
            >
              <Button icon={<UploadOutlined />}>上传 .txt / .md</Button>
            </Upload>
            <Form.Item
              name="optimize"
              valuePropName="checked"
              initialValue
              style={{ marginBottom: 0 }}
            >
              <Checkbox>导入后自动润色</Checkbox>
            </Form.Item>
          </Space>
          <Form.Item name="instructions" label="额外要求" style={{ marginTop: 16 }}>
            <Input placeholder="例如：多举生活例子，语气轻松一点" />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
