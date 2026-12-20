import { useEffect, useState } from "react";
import {
  Alert,
  App,
  Button,
  Card,
  Col,
  Row,
  Select,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
} from "antd";
import { CheckCircleFilled, PictureOutlined } from "@ant-design/icons";
import { api } from "../api";
import type {
  Episode,
  EpisodeStyleState,
  StyleGroup,
  VideoStyle,
} from "../types";

const LOCKED_STATUSES = new Set([
  "DRAFT",
  "TOPIC_CONFIRMED",
  "SCRIPTING",
  "SCRIPT_REVIEW",
  "CANCELLED",
]);

interface Props {
  episode: Episode;
  refreshKey: number;
  onChanged: () => void | Promise<void>;
}

export default function StyleTab({ episode, refreshKey, onChanged }: Props) {
  const { message } = App.useApp();
  const [styles, setStyles] = useState<VideoStyle[]>([]);
  const [styleState, setStyleState] = useState<EpisodeStyleState | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [groupSaving, setGroupSaving] = useState(false);
  const [groupDraft, setGroupDraft] = useState<Record<string, string>>({});

  const load = async () => {
    setLoading(true);
    try {
      const [styleResult, stateResult] = await Promise.all([
        api.listStyles(),
        api.getEpisodeStyle(episode.id),
      ]);
      setStyles(styleResult.styles);
      setStyleState(stateResult);
      setGroupDraft({});
    } catch (error) {
      message.error(String(error));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [episode.id, episode.status, episode.version, refreshKey]);

  const selectedIds = episode.style_ids ?? [];
  const selectedStyles = selectedIds
    .map((styleId) => styles.find((style) => style.id === styleId))
    .filter((style): style is VideoStyle => Boolean(style));
  const selectedNames = selectedIds.map(
    (styleId) => styles.find((style) => style.id === styleId)?.name ?? styleId,
  );
  const locked = LOCKED_STATUSES.has(episode.status);
  const taskRunning = Boolean(episode.current_node);
  const groups = styleState?.groups ?? [];
  const remotionStatus = episode.remotion_meta?.status as string | undefined;
  const renderedGroups =
    remotionStatus && !["stale", "generating", "cancelled"].includes(remotionStatus)
      ? (episode.remotion_meta?.group_styles as
          | Record<string, string>
          | undefined)
      : undefined;
  const pendingChanges = groups.some((group) => {
    const value = groupDraft[group.key] ?? group.style_id;
    if (value !== group.style_id) return true;
    const rendered = renderedGroups?.[group.key];
    return rendered !== undefined && rendered !== value;
  });

  const toggleStyle = async (style: VideoStyle) => {
    if (locked || taskRunning || busyId) return;
    const removing = selectedIds.includes(style.id);
    const nextIds = removing
      ? selectedIds.filter((styleId) => styleId !== style.id)
      : [...selectedIds, style.id];
    setBusyId(style.id);
    try {
      await api.updateEpisodeStyles(episode.id, nextIds);
      message.success(
        removing
          ? `已从风格列表移出「${style.name}」`
          : `已把「${style.name}」加入风格列表`,
      );
      await onChanged();
    } catch (error) {
      message.error(String(error));
    } finally {
      setBusyId(null);
    }
  };

  const saveGroupStyles = async () => {
    if (locked || taskRunning || groupSaving || !styleState) return;
    const payload: Record<string, string> = {};
    for (const group of styleState.groups) {
      payload[group.key] = groupDraft[group.key] ?? group.style_id;
    }
    setGroupSaving(true);
    try {
      const next = await api.updateEpisodeGroupStyles(episode.id, payload);
      message.success(
        next.current_node
          ? "已保存分镜组风格，正在重新生成受影响镜头并重渲染"
          : "已保存分镜组风格",
      );
      await onChanged();
    } catch (error) {
      message.error(String(error));
    } finally {
      setGroupSaving(false);
    }
  };

  return (
    <Space direction="vertical" size={16} style={{ width: "100%" }}>
      <Card>
        <Space wrap align="center">
          <Typography.Title level={5} style={{ margin: 0 }}>
            视频风格
          </Typography.Title>
          <Tag color={selectedIds.length ? "purple" : "default"}>
            {selectedIds.length
              ? `已选 ${selectedIds.length} 种`
              : "未选择（默认 Claude 暖纸）"}
          </Tag>
          {selectedNames.map((name) => (
            <Tag key={name} color="purple">
              {name}
            </Tag>
          ))}
          {episode.status === "STORYBOARDING" && <Tag color="blue">脚本已确认</Tag>}
        </Space>
        <Typography.Paragraph
          type="secondary"
          style={{ marginBottom: 0, marginTop: 8 }}
        >
          可多选风格；每个分镜组固定一种风格，同一个视频的不同分镜组可以混用不同风格。加入或移出风格列表不会触发重渲染；修改分镜组风格后点击「保存并重渲染」才会重新生成并渲染受影响的分镜组。风格只影响画面，不改脚本、分镜和配音。
        </Typography.Paragraph>
        {locked && (
          <Alert
            style={{ marginTop: 12 }}
            type="info"
            showIcon
            message="确认脚本后才能选择视频风格"
            description="先回到「脚本」Tab 点击「确认脚本」，再回来挑选风格。"
          />
        )}
        {taskRunning && (
          <Alert
            style={{ marginTop: 12 }}
            type="warning"
            showIcon
            message="当前有任务在执行"
            description="请等待任务完成或取消后再切换视频风格。"
          />
        )}
        {selectedIds.length === 0 && !locked && (
          <Alert
            style={{ marginTop: 12 }}
            type="info"
            showIcon
            message="尚未选择风格"
            description="不选择时会继续使用项目原有的 Claude 暖纸风格（暖纸墨字与手写笔记感）。"
          />
        )}
      </Card>

      <Card
        title="分镜组固定风格"
        extra={
          <Space>
            <Typography.Text type="secondary">
              {pendingChanges
                ? "有未保存的分镜组风格修改"
                : "同一分镜组固定一种风格"}
            </Typography.Text>
            <Button
              type="primary"
              loading={groupSaving}
              disabled={locked || taskRunning || groupSaving || !pendingChanges}
              onClick={saveGroupStyles}
            >
              保存并重渲染
            </Button>
          </Space>
        }
      >
        {styleState && styleState.groups.length > 0 ? (
          <Table
            rowKey="key"
            size="small"
            pagination={false}
            loading={loading}
            dataSource={styleState.groups}
            columns={[
              {
                title: "分镜组",
                dataIndex: "label",
                render: (value: string, row: StyleGroup) => (
                  <Tag color={row.key.startsWith("shot:") ? "default" : "blue"}>
                    {value}
                  </Tag>
                ),
              },
              {
                title: "镜头",
                dataIndex: "shot_seqs",
                width: 180,
                render: (seqs: number[]) =>
                  seqs.map((seq) => `#${seq}`).join("、"),
              },
              {
                title: "固定风格",
                dataIndex: "style_id",
                width: 240,
                render: (value: string, row: StyleGroup) =>
                  selectedIds.length ? (
                    <Select
                      style={{ width: 200 }}
                      value={groupDraft[row.key] ?? value}
                      loading={groupSaving}
                      disabled={locked || taskRunning || groupSaving}
                      options={selectedStyles.map((style) => ({
                        value: style.id,
                        label: style.name,
                      }))}
                      onChange={(next) =>
                        setGroupDraft((prev) => ({
                          ...prev,
                          [row.key]: next,
                        }))
                      }
                    />
                  ) : (
                    <Tag>Claude 暖纸（默认）</Tag>
                  ),
              },
            ]}
          />
        ) : (
          <Alert
            type="info"
            showIcon
            message="还没有分镜组"
            description="生成分镜后，可在这里为每个分镜组固定一种风格；同一分镜组的所有镜头会共用该风格。"
          />
        )}
      </Card>

      <Spin spinning={loading}>
        <Space direction="vertical" size={12} style={{ width: "100%" }}>
          <Typography.Title level={5} style={{ margin: 0 }}>
            可选风格列表（可多选）
          </Typography.Title>
          <Row gutter={[16, 16]}>
            {styles.map((style) => {
              const active = selectedIds.includes(style.id);
              return (
                <Col key={style.id} xs={24} sm={12} lg={8} xl={6}>
                  <Card
                    className={`style-card${active ? " style-card-active" : ""}`}
                    hoverable
                    cover={
                      style.preview ? (
                        <div className="style-preview">
                          <img src={style.preview} alt={`${style.name} 预览`} loading="lazy" />
                        </div>
                      ) : (
                        <div className="style-preview style-preview-empty">
                          <PictureOutlined />
                        </div>
                      )
                    }
                    actions={[
                      <Button
                        key="apply"
                        type={active ? "default" : "primary"}
                        loading={busyId === style.id}
                        disabled={locked || taskRunning || !!busyId}
                        icon={active ? <CheckCircleFilled /> : undefined}
                        onClick={() => toggleStyle(style)}
                      >
                        {active ? "移出风格列表" : "加入风格列表"}
                      </Button>,
                    ]}
                  >
                    <Card.Meta
                      title={
                        <Space size={6} wrap>
                          <span>{style.name}</span>
                          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                            {style.name_en}
                          </Typography.Text>
                        </Space>
                      }
                      description={style.tagline}
                    />
                    <Typography.Paragraph
                      type="secondary"
                      className="style-description"
                      style={{ marginTop: 8, marginBottom: 0, fontSize: 12 }}
                    >
                      {style.description}
                    </Typography.Paragraph>
                    <div className="style-palette" style={{ marginTop: 10 }}>
                      {style.palette.map((color) => (
                        <span
                          key={color}
                          className="style-swatch"
                          style={{ background: color }}
                          title={color}
                        />
                      ))}
                    </div>
                    <Space wrap size={4} style={{ marginTop: 10 }}>
                      {style.highlights.map((item) => (
                        <Tag key={item}>{item}</Tag>
                      ))}
                    </Space>
                  </Card>
                </Col>
              );
            })}
          </Row>
        </Space>
      </Spin>
    </Space>
  );
}
