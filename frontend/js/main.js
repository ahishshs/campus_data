/* ============================================================
 * 高校综合信息管理系统 · 前端脚本
 * ============================================================ */

// ---------- 配置 ----------
const API_BASE = 'http://127.0.0.1:5000';

// ============================================================
// 1. fetchJSON：Fetch API 封装，返回 JSON，统一处理错误
// ============================================================
async function fetchJSON(url, options = {}) {
    try {
        const resp = await fetch(url, {
            headers: { 'Accept': 'application/json' },
            ...options,
        });
        if (!resp.ok) {
            // 后端返回的 JSON 里通常带 msg
            let msg = `HTTP ${resp.status}`;
            try {
                const errData = await resp.json();
                if (errData && errData.msg) msg = errData.msg;
            } catch (_) { /* ignore */ }
            throw new Error(msg);
        }
        return await resp.json();
    } catch (err) {
        console.error('[fetchJSON]', url, err);
        showToast(`请求失败：${err.message}`, 'error');
        throw err;
    }
}

// ============================================================
// 2. 工具函数
// ============================================================
function $(sel) { return document.querySelector(sel); }
function $$(sel) { return document.querySelectorAll(sel); }

function showToast(msg, type = 'info') {
    const t = $('#toast');
    t.textContent = msg;
    t.style.background = type === 'error' ? 'rgba(245,108,108,0.95)'
                       : type === 'success' ? 'rgba(103,194,58,0.95)'
                       : 'rgba(0,0,0,0.78)';
    t.classList.add('show');
    clearTimeout(t._timer);
    t._timer = setTimeout(() => t.classList.remove('show'), 2200);
}

function genderText(g) {
    return g === 1 ? '男' : g === 2 ? '女' : '-';
}

// ============================================================
// 3. 视图切换
// ============================================================
function switchView(viewName) {
    $$('.nav-item').forEach(a => a.classList.toggle('active', a.dataset.view === viewName));
    $$('.view').forEach(v => v.classList.toggle('active', v.id === `view-${viewName}`));

    // 切到对应视图时加载数据（避免一次性请求全部）
    const loaders = {
        dashboard: loadDashboard,
        colleges:  loadColleges,
        students:  () => loadStudents(1),
        dorms:     loadDorms,
        occupancy: loadOccupancy,
    };
    const fn = loaders[viewName];
    if (fn) fn();
}

// ============================================================
// 4. 数据总览
// ============================================================
async function loadDashboard() {
    try {
        // 并发请求四组数据
        const [colleges, students, occupancy] = await Promise.all([
            fetchJSON(`${API_BASE}/api/colleges/`),
            fetchJSON(`${API_BASE}/api/students/`),
            fetchJSON(`${API_BASE}/api/dormitories/occupancy`),
        ]);
        $('#kpi-colleges').textContent  = colleges.data.total;
        $('#kpi-students').textContent  = students.data.total;
        $('#kpi-buildings').textContent = occupancy.data.length;

        const avgRate = occupancy.data.length
            ? (occupancy.data.reduce((s, r) => s + (r.occupancy_rate || 0), 0) / occupancy.data.length).toFixed(1)
            : '0';
        $('#kpi-occupancy').textContent = avgRate + '%';

        renderCollegePieChart();
        renderScoreTrendChart();
        renderCollegeAvgChart();
        renderOccupancyChart('chart-occupancy', occupancy.data);

        $('#envBadge').textContent = `API: ${API_BASE}`;
    } catch (_) { /* showToast 已由 fetchJSON 处理 */ }
}

// ============================================================
// 5. 图表渲染
// ============================================================
let chartCollegePie  = null;
let chartScoreTrend  = null;
let chartCollegeAvg  = null;
let chartOccupancy   = null;
let chartOccFull     = null;

// ---------- 各学院人数占比（饼图） ----------
// 后端返回格式：[{name: '计算机学院', count: 8}, ...]
async function renderCollegePieChart() {
    const res = await fetchJSON(`${API_BASE}/api/colleges/student-count`);
    // 过滤掉人数为 0 的学院，避免饼图里出现 0% 的碎片
    const data = (res.data || []).filter(r => r.count > 0);

    const dom = document.getElementById('collegePie');
    if (!dom) return;
    if (!chartCollegePie) chartCollegePie = echarts.init(dom);
    chartCollegePie.setOption({
        tooltip: {
            trigger: 'item',
            formatter: '{b}<br/>{c} 人（{d}%）',
        },
        legend: {
            orient: 'vertical',
            right: 10,
            top: 'center',
            textStyle: { fontSize: 12 },
        },
        color: ['#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#909399', '#b37feb', '#36cfc9', '#ff85c0'],
        series: [{
            name: '学院人数',
            type: 'pie',
            radius: ['40%', '70%'],   // 环形饼图
            center: ['40%', '50%'],
            avoidLabelOverlap: true,
            itemStyle: {
                borderRadius: 6,
                borderColor: '#fff',
                borderWidth: 2,
            },
            label: {
                formatter: '{b}\n{d}%',
                fontSize: 12,
            },
            emphasis: {
                label: { show: true, fontSize: 14, fontWeight: 'bold' },
                itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.2)' },
            },
            data: data.map(r => ({ name: r.name, value: r.count })),
        }],
    });
}

// ---------- 历年平均成绩趋势（折线图） ----------
// 后端返回格式：[{year: '2024-1', avg: 82.89, sample_count: 55}, ...]
async function renderScoreTrendChart() {
    const res = await fetchJSON(`${API_BASE}/api/scores/trend`);
    const data = res.data || [];

    const dom = document.getElementById('scoreTrend');
    if (!dom) return;
    if (!chartScoreTrend) chartScoreTrend = echarts.init(dom);
    chartScoreTrend.setOption({
        tooltip: {
            trigger: 'axis',
            formatter: params => {
                const p = params[0];
                const d = data[p.dataIndex];
                return `${p.name}<br/>平均分：<b>${p.value}</b><br/>样本数：${d?.sample_count ?? '-'}`;
            },
        },
        grid: { left: 45, right: 20, top: 30, bottom: 35 },
        xAxis: {
            type: 'category',
            data: data.map(r => r.year),
            boundaryGap: false,
            axisLabel: { fontSize: 12 },
        },
        yAxis: {
            type: 'value',
            name: '平均分',
            min: v => Math.max(0, Math.floor(v.min - 5)),
            max: 100,
            axisLabel: { fontSize: 12 },
        },
        series: [{
            name: '平均分',
            type: 'line',
            data: data.map(r => r.avg),
            smooth: true,                    // 平滑曲线
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: { width: 3, color: '#409eff' },
            itemStyle: { color: '#409eff', borderWidth: 2, borderColor: '#fff' },
            areaStyle: {                     // 渐变填充区域
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: 'rgba(64,158,255,0.35)' },
                    { offset: 1, color: 'rgba(64,158,255,0.02)' },
                ]),
            },
            markPoint: {                     // 标记最高 / 最低点
                data: [
                    { type: 'max', name: '最高' },
                    { type: 'min', name: '最低' },
                ],
                symbolSize: 50,
            },
        }],
    });
}

async function renderCollegeAvgChart() {
    const res = await fetchJSON(`${API_BASE}/api/colleges/avg-score`);
    const data = (res.data || []).filter(r => r.avg_score != null);

    const dom = document.getElementById('chart-college-avg');
    if (!chartCollegeAvg) chartCollegeAvg = echarts.init(dom);
    chartCollegeAvg.setOption({
        tooltip: { trigger: 'axis' },
        grid: { left: 40, right: 20, top: 30, bottom: 40 },
        xAxis: {
            type: 'category',
            data: data.map(r => r.college_name),
            axisLabel: { interval: 0, rotate: 15, fontSize: 11 },
        },
        yAxis: { type: 'value', name: '平均分', min: 60 },
        series: [{
            type: 'bar',
            data: data.map(r => Number(r.avg_score)),
            itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: '#409eff' },
                    { offset: 1, color: '#a0cfff' },
                ]),
            },
            barMaxWidth: 40,
        }],
    });
}

function renderOccupancyChart(domId, data) {
    const dom = document.getElementById(domId);
    if (!dom) return;
    let chart = echarts.getInstanceByDom(dom);
    if (!chart) chart = echarts.init(dom);

    chart.setOption({
        tooltip: { trigger: 'item', formatter: '{b}<br/>已住 {c} 床 ({d}%)' },
        legend: { bottom: 0 },
        series: [{
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: true,
            itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
            label: { formatter: '{b}\n{c} 床' },
            data: data.map(r => ({
                name: r.building_no,
                value: r.occupied_beds,
            })),
        }],
    });

    // 存一下引用，窗口 resize 时重绘
    if (domId === 'chart-occupancy')      chartOccupancy = chart;
    if (domId === 'chart-occupancy-full') chartOccFull   = chart;
}

// 窗口尺寸变化时，图表自适应
window.addEventListener('resize', () => {
    [chartCollegePie, chartScoreTrend, chartCollegeAvg, chartOccupancy, chartOccFull]
        .forEach(c => c && c.resize());
});

// ============================================================
// 6. 表格渲染
// ============================================================
async function loadColleges() {
    const kw = $('#collegeKeyword').value.trim();
    const url = `${API_BASE}/api/colleges/?page_size=100` + (kw ? `&keyword=${encodeURIComponent(kw)}` : '');
    const res = await fetchJSON(url);
    const tbody = $('#collegeTable tbody');
    tbody.innerHTML = '';
    for (const c of res.data.list) {
        // 详情接口才带 student_count，这里退化为只显示基本信息 + 查看详情
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${c.college_code}</td>
            <td>${c.college_name}</td>
            <td>${c.dean_name || '-'}</td>
            <td>${c.phone || '-'}</td>
            <td>-</td><td>-</td>
            <td>
                <button class="btn sm" onclick="viewCollege(${c.college_id})">详情</button>
                <button class="btn sm danger" onclick="deleteCollege(${c.college_id})">删除</button>
            </td>`;
        tbody.appendChild(tr);
    }
}

async function viewCollege(id) {
    const res = await fetchJSON(`${API_BASE}/api/colleges/${id}`);
    const d = res.data;
    showToast(`${d.college_name}：学生 ${d.student_count}，宿舍 ${d.dorm_count}，课程 ${d.course_count}`, 'info');
}

async function deleteCollege(id) {
    if (!confirm('确定删除该学院？')) return;
    try {
        await fetchJSON(`${API_BASE}/api/colleges/${id}`, { method: 'DELETE' });
        showToast('删除成功', 'success');
        loadColleges();
    } catch (_) { /* 错误已在 fetchJSON 中提示 */ }
}

// 学生列表（带学院筛选 + 上一页/下一页分页）
let studentPage = 1;
let studentTotalPages = 1;

// 给"学生管理"视图的学院下拉填充选项（只拉一次）
async function loadStudentCollegeOptions() {
    const sel = $('#studentCollegeFilter');
    if (!sel || sel.options.length > 1) return; // 已加载
    try {
        const res = await fetchJSON(`${API_BASE}/api/colleges/?page_size=200`);
        for (const c of res.data.list) {
            const opt = document.createElement('option');
            opt.value = c.college_id;
            opt.textContent = c.college_name;
            sel.appendChild(opt);
        }
    } catch (_) { /* fetchJSON 已 toast */ }
}

async function loadStudents(page = 1) {
    studentPage = page;
    const kw = ($('#studentKeyword') || {}).value
        ? $('#studentKeyword').value.trim()
        : '';
    const collegeId = ($('#studentCollegeFilter') || {}).value || '';

    // 拼参数（自动忽略空值）
    const params = new URLSearchParams({ page, page_size: 10 });
    if (kw)        params.set('keyword', kw);
    if (collegeId) params.set('college_id', collegeId);

    try {
        const res = await fetchJSON(`${API_BASE}/api/students/?${params.toString()}`);
        const { list, total, page_size } = res.data;
        studentTotalPages = Math.max(1, Math.ceil(total / page_size));

        const tbody = $('#studentTable tbody');
        tbody.innerHTML = '';
        if (!list.length) {
            tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#999;padding:30px;">暂无数据</td></tr>`;
        } else {
            for (const s of list) {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>${s.student_no}</td>
                    <td>${s.student_name}</td>
                    <td>${genderText(s.gender)}</td>
                    <td>${s.college_name || '-'}</td>
                    <td>${s.class_name || '-'}</td>
                    <td>${s.enrollment_year || '-'}</td>
                    <td>${s.phone || '-'}</td>
                    <td>
                        <button class="btn sm" onclick="viewScorecard(${s.student_id})">成绩单</button>
                        <button class="btn sm danger" onclick="deleteStudent(${s.student_id})">删除</button>
                    </td>`;
                tbody.appendChild(tr);
            }
        }

        // 上一页 / 下一页分页渲染
        const info = $('#studentPageInfo');
        if (info) info.textContent = `第 ${page} / ${studentTotalPages} 页 · 共 ${total} 条`;
        const prev = $('#studentPrevPage');
        const next = $('#studentNextPage');
        if (prev) prev.disabled = (page <= 1);
        if (next) next.disabled = (page >= studentTotalPages);
    } catch (_) { /* fetchJSON 已 toast */ }
}

async function viewScorecard(id) {
    const res = await fetchJSON(`${API_BASE}/api/students/${id}/scorecard`);
    const items = res.data.items || [];
    if (!items.length) return showToast('该生暂无选课记录', 'info');
    const msg = items.map(i => `${i.course_name}(${i.credits}分) = ${i.score}`).join('；');
    showToast(msg, 'info');
}

async function deleteStudent(id) {
    if (!confirm('确定删除该学生？')) return;
    try {
        await fetchJSON(`${API_BASE}/api/students/${id}`, { method: 'DELETE' });
        showToast('删除成功', 'success');
        loadStudents(studentPage);
    } catch (_) { /* ... */ }
}

async function loadDorms() {
    const kw = $('#dormKeyword').value.trim();
    const url = `${API_BASE}/api/dormitories/?page_size=100` + (kw ? `&keyword=${encodeURIComponent(kw)}` : '');
    const res = await fetchJSON(url);
    const tbody = $('#dormTable tbody');
    tbody.innerHTML = '';
    for (const d of res.data.list) {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${d.dorm_no}</td>
            <td>${d.building_no}</td>
            <td>${d.floor}</td>
            <td>${d.capacity}</td>
            <td>${d.occupied ?? 0}</td>
            <td>${d.college_name || '-'}</td>
            <td>
                <button class="btn sm danger" onclick="deleteDorm(${d.dorm_id})">删除</button>
            </td>`;
        tbody.appendChild(tr);
    }
}

async function deleteDorm(id) {
    if (!confirm('确定删除该宿舍？')) return;
    try {
        await fetchJSON(`${API_BASE}/api/dormitories/${id}`, { method: 'DELETE' });
        showToast('删除成功', 'success');
        loadDorms();
    } catch (_) { /* ... */ }
}

async function loadOccupancy() {
    const res = await fetchJSON(`${API_BASE}/api/dormitories/occupancy`);
    const data = res.data || [];

    // 图表（大图）
    renderOccupancyChart('chart-occupancy-full', data);

    // 表格
    const tbody = $('#occupancyTable tbody');
    tbody.innerHTML = '';
    for (const r of data) {
        const tr = document.createElement('tr');
        const rateClass = r.occupancy_rate >= 80 ? 'color:var(--color-danger)'
                      : r.occupancy_rate >= 50 ? 'color:var(--color-warning)'
                      : 'color:var(--color-success)';
        tr.innerHTML = `
            <td>${r.building_no}</td>
            <td>${r.dorm_count}</td>
            <td>${r.total_beds}</td>
            <td>${r.occupied_beds}</td>
            <td>${r.available_beds}</td>
            <td style="${rateClass};font-weight:600">${r.occupancy_rate ?? 0}%</td>`;
        tbody.appendChild(tr);
    }
}

// ============================================================
// 7. 初始化
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    // 导航点击
    $$('.nav-item').forEach(a => {
        a.addEventListener('click', () => switchView(a.dataset.view));
    });

    // 搜索框回车刷新
    $('#collegeKeyword').addEventListener('keyup', e => { if (e.key === 'Enter') loadColleges(); });
    $('#studentKeyword').addEventListener('keyup', e => { if (e.key === 'Enter') loadStudents(1); });
    $('#dormKeyword').addEventListener('keyup',  e => { if (e.key === 'Enter') loadDorms(); });

    // 刷新按钮
    $('#btnReloadColleges').addEventListener('click', loadColleges);
    $('#btnReloadStudents').addEventListener('click', () => loadStudents(1));
    $('#btnReloadDorms').addEventListener('click', loadDorms);

    // 学生管理：学院下拉切换直接触发搜索；上一页 / 下一页
    $('#studentCollegeFilter').addEventListener('change', () => loadStudents(1));
    $('#studentPrevPage').addEventListener('click', () => {
        if (studentPage > 1) loadStudents(studentPage - 1);
    });
    $('#studentNextPage').addEventListener('click', () => {
        if (studentPage < studentTotalPages) loadStudents(studentPage + 1);
    });

    // 提前把学院下拉选项准备好，切到学生视图时立即可用
    loadStudentCollegeOptions();

    // 首屏
    switchView('dashboard');
});
