import { useEffect, useMemo, useRef, useState } from "react";
import type { ChangeEvent } from "react";
import {
  App,
  Button,
  Card,
  Checkbox,
  Descriptions,
  Form,
  Input,
  InputNumber,
  Modal,
  Radio,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from "antd";
import {
  DeleteOutlined,
  DownloadOutlined,
  EyeOutlined,
  PlusOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { api } from "../api";
import type { Asset, AssetGenerateResponse, Episode } from "../types";
import { formatDate } from "../ui";

const ASSET_TYPES = ["background", "prop", "icon", "cover", "web_image"];
const GENERATABLE_ASSET_TYPES = ["background", "prop", "icon", "cover"];

export default function AssetsPage() {
  const { message, modal } = App.useApp();
  const [assets, setAssets] = useState<Asset[]>([]);
  const [episodes, setEpisodes] = useState<Episode[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [exporting, setExporting] = useState(false);
  const [exportingId, setExportingId] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const importInputRef = useRef<HTMLInputElement>(null);
  const [typeFilter, setTypeFilter] = useState<string>();
  const [statusFilter, setStatusFilter] = useState<string>();
  const [generateOpen, setGenerateOpen] = useState(false);
  const [mode, setMode] = useState<"text" | "episode">("episode");
  const [result, setResult] = useState<AssetGenerateResponse | null>(null);
  const [previewAsset, setPreviewAsset] = useState<Asset | null>(null);
  const [previewFailed, setPreviewFailed] = useState(false);
  const [form] = Form.useForm();

  const openPreview = (asset: Asset) => {
    setPreviewFailed(false);
    setPreviewAsset(asset);
  };

  const load = async () => {
    setLoading(true);
    try {
      const [assetData, episodeData] = await Promise.all([
        api.listAssets({ type: typeFilter, status: statusFilter }),
        api.listEpisodes(),
      ]);
      setAssets(assetData);
      setSelectedIds((prev) => prev.filter((id) => assetData.some((item) => item.id === id)));
      setEpisodes(episodeData);
    } catch (error) {
      message.error(String(error));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [typeFilter, statusFilter]);

  const approve = async (asset: Asset) => {
    try {
      await api.approveAsset(asset.id);
      message.success("已批准");
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const reject = async (asset: Asset) => {
    try {
      await api.rejectAsset(asset.id);
      message.success("已拒绝");
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const exportOne = async (asset: Asset) => {
    setExportingId(asset.id);
    try {
      await api.downloadAsset(asset.id);
    } catch (error) {
      message.error(String(error));
    } finally {
      setExportingId(null);
    }
  };

  const exportMany = async (ids: string[]) => {
    if (!ids.length) return;
    setExporting(true);
    try {
      const { exported, missing } = await api.exportAssets(ids);
      message.success(
        missing > 0
          ? `已导出 ${exported} 个文件，${missing} 个文件缺失（详见 manifest.json）`
          : `已导出 ${exported} 个资产（原图 + manifest.json）`,
      );
    } catch (error) {
      message.error(String(error));
    } finally {
      setExporting(false);
    }
  };

  const importZip = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setImporting(true);
    try {
      const result = await api.importAssets(file);
      const summary = [
        `导入 ${result.imported} 个`,
        result.skipped ? `跳过 ${result.skipped} 个已存在` : "",
        result.failed ? `失败 ${result.failed} 个` : "",
      ]
        .filter(Boolean)
        .join("，");
      if (result.failed > 0) {
        message.warning(`导入完成：${summary}`);
        if (result.errors.length) {
          message.error(result.errors.slice(0, 3).join("；"));
        }
      } else {
        message.success(`导入完成：${summary}`);
      }
      await load();
    } catch (error) {
      message.error(String(error));
    } finally {
      setImporting(false);
    }
  };

  const removeAssets = async (ids: string[]) => {
    setDeleting(true);
    try {
      const results = await Promise.allSettled(ids.map((id) => api.deleteAsset(id)));
      const deletedIds = ids.filter((_, index) => results[index].status === "fulfilled");
      const failedCount = ids.length - deletedIds.length;
      if (deletedIds.length > 0) {
        message.success(
          failedCount > 0
            ? `已删除 ${deletedIds.length} 个资产，${failedCount} 个失败`
            : `已删除 ${deletedIds.length} 个资产`,
        );
      }
      if (failedCount > 0) {
        const rejected = results.find(
          (result): result is PromiseRejectedResult => result.status === "rejected",
        );
        message.error(`删除失败：${rejected ? String(rejected.reason) : "未知错误"}`);
      }
      if (previewAsset && deletedIds.includes(previewAsset.id)) {
        setPreviewAsset(null);
      }
      setSelectedIds((prev) => prev.filter((id) => !deletedIds.includes(id)));
      await load();
    } finally {
      setDeleting(false);
    }
  };

  const confirmDelete = (items: Asset[]) => {
    if (!items.length) return;
    modal.confirm({
      title: items.length === 1 ? `删除资产「${items[0].name}」？` : `删除 ${items.length} 个资产？`,
      content:
        "资产记录将从资产库移除；data/assets 下未被其他资产引用的文件会一并清理，角色包等库外文件保留。删除后不可恢复。",
      okText: "删除",
      okButtonProps: { danger: true },
      onOk: () => removeAssets(items.map((item) => item.id)),
    });
  };

  const generate = async () => {
    const values = await form.validateFields();
    try {
      const payload = {
        asset_type: values.asset_type,
        count: values.count,
        auto_approve: values.auto_approve,
        force: values.force,
      };
      const response =
        mode === "episode"
          ? await api.generateAssetsForEpisode(values.episode_id, payload)
          : await api.generateAssetsFromText({ ...payload, text: values.text });
      setResult(response);
      message.success(`已处理 ${response.items.length} 个素材`);
      setGenerateOpen(false);
      await load();
    } catch (error) {
      message.error(String(error));
    }
  };

  const approvedCount = useMemo(
    () => assets.filter((item) => item.status === "APPROVED").length,
    [assets],
  );

  return (
    <Space direction="vertical" size={18} className="page-stack">
      <div className="page-heading">
        <div>
          <Typography.Title level={2}>资产库</Typography.Title>
          <Typography.Paragraph type="secondary">
            背景、道具、图标和封面；入库保存到本地 data/assets，按 reuse_key 复用。
          </Typography.Paragraph>
        </div>
        <Space>
          <Tag color="green">已批准 {approvedCount}</Tag>
          <Select
            allowClear
            placeholder="类型"
            style={{ width: 130 }}
            value={typeFilter}
            onChange={setTypeFilter}
            options={ASSET_TYPES.map((value) => ({ value }))}
          />
          <Select
            allowClear
            placeholder="状态"
            style={{ width: 130 }}
            value={statusFilter}
            onChange={setStatusFilter}
            options={["APPROVED", "CANDIDATE", "REJECTED"].map((value) => ({ value }))}
          />
          <Button icon={<ReloadOutlined />} onClick={load}>
            刷新
          </Button>
          <Button
            icon={<UploadOutlined />}
            loading={importing}
            title="导入由「导出」生成的资产 ZIP（原图 + manifest.json）"
            onClick={() => importInputRef.current?.click()}
          >
            导入
          </Button>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              form.resetFields();
              form.setFieldsValue({ mode: "episode", count: 1 });
              setMode("episode");
              setGenerateOpen(true);
            }}
          >
            生成素材
          </Button>
        </Space>
      </div>

      <Card>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 12,
          }}
        >
          <Space wrap>
            <Typography.Text type="secondary">
              已选 {selectedIds.length} / {assets.length}
            </Typography.Text>
            <Button
              icon={<DownloadOutlined />}
              disabled={!selectedIds.length || exporting}
              loading={exporting}
              onClick={() => exportMany(selectedIds)}
            >
              导出选中
            </Button>
            <Button
              icon={<DownloadOutlined />}
              disabled={!assets.length || exporting}
              loading={exporting}
              onClick={() => exportMany(assets.map((item) => item.id))}
            >
              导出全部
            </Button>
            <Button
              danger
              icon={<DeleteOutlined />}
              disabled={!selectedIds.length || deleting}
              loading={deleting}
              onClick={() =>
                confirmDelete(assets.filter((item) => selectedIds.includes(item.id)))
              }
            >
              删除选中
            </Button>
          </Space>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            导出为 ZIP（原图 + manifest.json），可重新导入
          </Typography.Text>
        </div>
        <input
          ref={importInputRef}
          type="file"
          accept=".zip,application/zip"
          style={{ display: "none" }}
          onChange={importZip}
        />
        <Table
          loading={loading}
          rowKey="id"
          dataSource={assets}
          pagination={{ pageSize: 20 }}
          scroll={{ x: 1200 }}
          rowSelection={{
            selectedRowKeys: selectedIds,
            onChange: (keys) => setSelectedIds(keys.map(String)),
          }}
          columns={[
            {
              title: "预览",
              key: "preview",
              width: 112,
              render: (_, row) => (
                <AssetThumbnail asset={row} onPreview={() => openPreview(row)} />
              ),
            },
            {
              title: "名称",
              dataIndex: "name",
              render: (name, row) => (
                <Space direction="vertical" size={0}>
                  <Typography.Text strong>{name}</Typography.Text>
                  <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                    {row.type} · {row.width}×{row.height}
                  </Typography.Text>
                </Space>
              ),
            },
            {
              title: "reuse_key",
              dataIndex: "reuse_key",
              ellipsis: true,
            },
            {
              title: "状态",
              dataIndex: "status",
              width: 110,
              render: (status) => (
                <Tag color={status === "APPROVED" ? "green" : status === "REJECTED" ? "red" : "gold"}>
                  {status}
                </Tag>
              ),
            },
            {
              title: "来源",
              dataIndex: "source",
              width: 110,
            },
            {
              title: "更新时间",
              dataIndex: "created_at",
              width: 170,
              render: (value) => formatDate(value),
            },
            {
              title: "操作",
              width: 400,
              render: (_, row) => (
                <Space wrap>
                  <Button size="small" icon={<EyeOutlined />} onClick={() => openPreview(row)}>
                    预览
                  </Button>
                  <Button
                    size="small"
                    icon={<DownloadOutlined />}
                    loading={exportingId === row.id}
                    onClick={() => exportOne(row)}
                  >
                    导出
                  </Button>
                  {row.status !== "APPROVED" && (
                    <Button size="small" type="primary" onClick={() => approve(row)}>
                      批准
                    </Button>
                  )}
                  {row.status !== "REJECTED" && (
                    <Button size="small" danger onClick={() => reject(row)}>
                      拒绝
                    </Button>
                  )}
                  <Button
                    size="small"
                    danger
                    icon={<DeleteOutlined />}
                    onClick={() => confirmDelete([row])}
                  >
                    删除
                  </Button>
                </Space>
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title="生成演示素材"
        open={generateOpen}
        onCancel={() => setGenerateOpen(false)}
        onOk={generate}
        okText="开始生成"
        width={640}
      >
        <Radio.Group
          value={mode}
          onChange={(event) => setMode(event.target.value)}
          style={{ marginBottom: 16 }}
          options={[
            { label: "按视频期文稿", value: "episode" },
            { label: "自由文本", value: "text" },
          ]}
          optionType="button"
        />
        <Form form={form} layout="vertical">
          {mode === "episode" ? (
            <Form.Item name="episode_id" label="视频期" rules={[{ required: true }]}>
              <Select
                showSearch
                optionFilterProp="label"
                options={episodes.map((item) => ({
                  value: item.id,
                  label: `${item.title}（${item.status}）`,
                }))}
              />
            </Form.Item>
          ) : (
            <Form.Item name="text" label="素材描述" rules={[{ required: true }]}>
              <Input.TextArea rows={4} placeholder="例如：解释太阳光穿过三棱镜后的色散" />
            </Form.Item>
          )}
          <Space size={16} wrap>
            <Form.Item name="asset_type" label="类型">
              <Select
                allowClear
                placeholder="自动判断"
                style={{ width: 150 }}
                options={GENERATABLE_ASSET_TYPES.map((value) => ({ value }))}
              />
            </Form.Item>
            <Form.Item name="count" label="数量" initialValue={1}>
              <InputNumber min={1} max={3} />
            </Form.Item>
            <Form.Item name="auto_approve" label="自动批准" valuePropName="checked">
              <Checkbox>生成后直接批准</Checkbox>
            </Form.Item>
            <Form.Item name="force" label="强制重生成" valuePropName="checked">
              <Checkbox>忽略已有资产</Checkbox>
            </Form.Item>
          </Space>
        </Form>
        <AlertHint />
      </Modal>

      <Modal
        title={previewAsset ? `资产预览 · ${previewAsset.name}` : "资产预览"}
        open={!!previewAsset}
        onCancel={() => setPreviewAsset(null)}
        footer={
          <Space>
            {previewAsset && (
              <>
                <Button
                  icon={<DownloadOutlined />}
                  loading={exportingId === previewAsset.id}
                  onClick={() => exportOne(previewAsset)}
                >
                  导出图片
                </Button>
                <Button
                  href={api.assetPathUrl(previewAsset.path)}
                  target="_blank"
                  rel="noreferrer"
                >
                  新标签打开
                </Button>
              </>
            )}
            <Button onClick={() => setPreviewAsset(null)}>关闭</Button>
          </Space>
        }
        width={780}
      >
        {previewAsset && (
          <Space direction="vertical" size={16} style={{ width: "100%" }}>
            <div className="asset-preview-stage">
              {previewFailed ? (
                <Typography.Text type="secondary">
                  图片文件不存在或无法读取
                </Typography.Text>
              ) : (
                <img
                  src={api.assetPathUrl(previewAsset.path)}
                  alt={previewAsset.name}
                  onError={() => setPreviewFailed(true)}
                />
              )}
            </div>
            <Descriptions column={2} size="small" bordered>
              <Descriptions.Item label="类型">{previewAsset.type}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag
                  color={
                    previewAsset.status === "APPROVED"
                      ? "green"
                      : previewAsset.status === "REJECTED"
                        ? "red"
                        : "gold"
                  }
                >
                  {previewAsset.status}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="尺寸">
                {previewAsset.width} × {previewAsset.height}
              </Descriptions.Item>
              <Descriptions.Item label="来源">{previewAsset.source}</Descriptions.Item>
              <Descriptions.Item label="reuse_key" span={2}>
                {previewAsset.reuse_key}
              </Descriptions.Item>
              {(previewAsset.provider || previewAsset.model) && (
                <Descriptions.Item label="模型" span={2}>
                  {[previewAsset.provider, previewAsset.model].filter(Boolean).join(" · ")}
                </Descriptions.Item>
              )}
              {previewAsset.reference && (
                <Descriptions.Item label="来源链接" span={2}>
                  <a href={previewAsset.reference} target="_blank" rel="noreferrer">
                    {previewAsset.reference}
                  </a>
                </Descriptions.Item>
              )}
              {previewAsset.meta?.license && (
                <Descriptions.Item label="许可" span={2}>
                  {previewAsset.meta.license}
                </Descriptions.Item>
              )}
              {previewAsset.meta?.description && (
                <Descriptions.Item label="图片说明" span={2}>
                  {previewAsset.meta.description}
                </Descriptions.Item>
              )}
              <Descriptions.Item label="文件路径" span={2}>
                {previewAsset.path}
              </Descriptions.Item>
              {previewAsset.prompt && (
                <Descriptions.Item label="Prompt" span={2}>
                  {previewAsset.prompt}
                </Descriptions.Item>
              )}
              <Descriptions.Item label="更新时间" span={2}>
                {formatDate(previewAsset.created_at)}
              </Descriptions.Item>
            </Descriptions>
          </Space>
        )}
      </Modal>

      <Modal
        title="生成结果"
        open={!!result}
        onCancel={() => setResult(null)}
        footer={<Button onClick={() => setResult(null)}>关闭</Button>}
        width={720}
      >
        <Table
          rowKey={(row) => row.asset.id}
          pagination={false}
          dataSource={result?.items ?? []}
          columns={[
            { title: "状态", dataIndex: "status", width: 130 },
            { title: "名称", render: (_, row) => row.asset.name },
            { title: "reuse_key", render: (_, row) => row.asset.reuse_key },
            {
              title: "结果",
              render: (_, row) => (
                <Tag color={row.asset.status === "APPROVED" ? "green" : "gold"}>
                  {row.asset.status}
                </Tag>
              ),
            },
          ]}
        />
      </Modal>
    </Space>
  );
}

function AssetThumbnail({
  asset,
  onPreview,
}: {
  asset: Asset;
  onPreview: () => void;
}) {
  const [failed, setFailed] = useState(false);
  return (
    <button
      type="button"
      className="asset-thumb"
      onClick={onPreview}
      title="点击预览资产"
      aria-label={`预览 ${asset.name}`}
    >
      {failed ? (
        <span className="asset-thumb-empty">无预览</span>
      ) : (
        <img
          src={api.assetPathUrl(asset.path)}
          alt={asset.name}
          loading="lazy"
          onError={() => setFailed(true)}
        />
      )}
    </button>
  );
}

function AlertHint() {
  return (
    <Typography.Paragraph type="secondary" style={{ marginBottom: 0 }}>
      只生成无文字的背景、道具、图标或封面；角色立绘和含文字卡片不会走图片生成。
      新图默认 CANDIDATE，需要在资产库批准后才会被复用。
    </Typography.Paragraph>
  );
}
