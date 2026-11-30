const { createApp, nextTick } = Vue;

const TYPE_LABELS = {
  ac: '空调', light: '照明', socket: '插座', fridge: '冰箱',
  water_heater: '热水器', tv: '电视', washer: '洗衣机', other: '其他'
};
const ALERT_TYPES = { overload: '过载', offline: '离线', anomaly: '异常用电' };
const OPT_TYPES = { peak_shift: '峰谷转移', standby: '待机功耗', high_consumption: '高耗能', schedule: '定时优化' };
const SEVERITY = { critical: '严重', warning: '警告', info: '提示' };

function emptySummary() {
  return { total_kwh: 0, total_cost: 0, peak_hour_kwh: 0, valley_hour_kwh: 0,
           by_device: [], by_room: [], daily: [], hourly: [] };
}
function emptyDash() {
  return { today_kwh: 0, today_cost: 0, week_kwh: 0, week_cost: 0, month_kwh: 0, month_cost: 0,
           online_devices: 0, total_devices: 0, active_devices: 0, open_alerts: 0,
           suggestions: 0, potential_saving_cost: 0, hourly_power: [], device_ranking: [] };
}

createApp({
  data() {
    return {
      token: localStorage.getItem('token') || '',
      user: {},
      loginForm: { username: 'demo', password: 'demo123' },
      loginError: '',
      loading: false,
      toast: '',
      page: 'dashboard',
      menus: [
        { key: 'dashboard', name: '概览', icon: '概' },
        { key: 'devices', name: '设备管理', icon: '设' },
        { key: 'energy', name: '能耗分析', icon: '能' },
        { key: 'alerts', name: '告警中心', icon: '警' },
        { key: 'optimizations', name: '优化建议', icon: '优' }
      ],
      homes: [], currentHome: null, homeId: null,
      rooms: [], devices: [],
      summary: emptySummary(),
      dash: emptyDash(),
      alerts: [], opts: [],
      filters: { room: '', type: '' },
      days: 7,
      alertFilter: 'open',
      showAdd: false,
      newDevice: { name: '', type: 'ac', room_id: null, rated_power_w: 1000, standby_power_w: 1, controllable: true },
      detail: null,
      charts: {},
      typeLabels: TYPE_LABELS
    };
  },

  computed: {
    pageTitle() {
      const m = this.menus.find(x => x.key === this.page);
      return m ? m.name : '';
    },
    filteredDevices() {
      return this.devices.filter(d => {
        if (this.filters.room && d.room_id !== Number(this.filters.room)) return false;
        if (this.filters.type && d.type !== this.filters.type) return false;
        return true;
      });
    },
    totalSaving() {
      return this.opts.filter(o => o.status === 'new')
        .reduce((s, o) => s + (o.estimated_saving_cost || 0), 0);
    }
  },

  methods: {
    fmt(v, n = 2) { return Number(v || 0).toFixed(n); },
    roomName(id) { const r = this.rooms.find(x => x.id === id); return r ? r.name : '未分配'; },
    alertTypeLabel(t) { return ALERT_TYPES[t] || t; },
    optTypeLabel(t) { return OPT_TYPES[t] || t; },
    severityLabel(s) { return SEVERITY[s] || s; },

    async api(path, options = {}) {
      const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
      if (this.token) headers.Authorization = 'Bearer ' + this.token;
      const res = await fetch(path, Object.assign({}, options, { headers }));
      if (res.status === 401) { this.logout(); throw new Error('登录已失效'); }
      if (!res.ok) {
        let detail = '请求失败';
        try { const j = await res.json(); detail = j.detail || detail; } catch (e) {}
        throw new Error(detail);
      }
      const text = await res.text();
      return text ? JSON.parse(text) : null;
    },

    notify(msg) {
      this.toast = msg;
      clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => { this.toast = ''; }, 2600);
    },

    async login() {
      this.loginError = '';
      this.loading = true;
      try {
        const res = await this.api('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify(this.loginForm)
        });
        this.token = res.access_token;
        localStorage.setItem('token', this.token);
        await this.boot();
      } catch (e) {
        this.loginError = e.message;
      } finally {
        this.loading = false;
      }
    },

    logout() {
      this.token = '';
      localStorage.removeItem('token');
      this.user = {}; this.homes = []; this.currentHome = null; this.homeId = null;
      Object.values(this.charts).forEach(c => c && c.dispose && c.dispose());
      this.charts = {};
    },

    async boot() {
      const me = await this.api('/api/auth/me');
      this.user = me;
      this.homes = await this.api('/api/homes');
      if (!this.homes.length) { this.notify('暂无家庭数据'); return; }
      this.currentHome = this.homes[0];
      this.homeId = this.currentHome.id;
      await this.loadAll();
    },

    async loadAll() {
      if (!this.homeId) return;
      this.loading = true;
      try {
        const hid = this.homeId;
        const [rooms, devices, dash, summary, alerts, opts] = await Promise.all([
          this.api(`/api/homes/${hid}/rooms`),
          this.api(`/api/homes/${hid}/devices`),
          this.api(`/api/homes/${hid}/dashboard`),
          this.api(`/api/homes/${hid}/energy/summary?days=${this.days}`),
          this.api(`/api/homes/${hid}/alerts?resolved=false`),
          this.api(`/api/homes/${hid}/optimizations`)
        ]);
        this.rooms = rooms; this.devices = devices;
        this.dash = dash; this.summary = summary;
        this.alerts = alerts; this.opts = opts;
        await nextTick();
        this.renderCharts();
      } catch (e) {
        this.notify(e.message);
      } finally {
        this.loading = false;
      }
    },

    go(page) {
      this.page = page;
      nextTick(() => this.renderCharts());
    },

    async simulate() {
      this.loading = true;
      try {
        const res = await this.api(`/api/homes/${this.homeId}/simulate`, {
          method: 'POST', body: JSON.stringify({ minutes: 5, steps: 12 })
        });
        await this.loadAll();
        this.notify(`已生成 ${res.inserted} 条遥测记录`);
      } catch (e) { this.notify(e.message); } finally { this.loading = false; }
    },

    async scanAlerts() {
      this.loading = true;
      try {
        const res = await this.api(`/api/homes/${this.homeId}/alerts/scan`, { method: 'POST' });
        await this.loadAll();
        this.notify(res.created ? `发现 ${res.created} 条异常用电` : '未发现新的异常');
      } catch (e) { this.notify(e.message); } finally { this.loading = false; }
    },

    async toggle(device, value) {
      try {
        const updated = await this.api(`/api/devices/${device.id}/toggle`, {
          method: 'POST', body: JSON.stringify({ is_on: value })
        });
        Object.assign(device, updated);
        this.notify(`${device.name} 已${value ? '开启' : '关闭'}`);
      } catch (e) { this.notify(e.message); }
    },

    async addDevice() {
      if (!this.newDevice.name.trim()) { this.notify('请填写设备名称'); return; }
      try {
        await this.api(`/api/homes/${this.homeId}/devices`, {
          method: 'POST', body: JSON.stringify(this.newDevice)
        });
        this.showAdd = false;
        this.newDevice = { name: '', type: 'ac', room_id: null, rated_power_w: 1000, standby_power_w: 1, controllable: true };
        await this.loadAll();
        this.notify('设备已添加');
      } catch (e) { this.notify(e.message); }
    },

    async openDevice(device) {
      this.detail = device;
      await nextTick();
      try {
        const points = await this.api(`/api/devices/${device.id}/telemetry?hours=24`);
        this.renderDetailChart(points);
      } catch (e) { this.notify(e.message); }
    },

    async loadEnergy(days) {
      this.days = days;
      try {
        this.summary = await this.api(`/api/homes/${this.homeId}/energy/summary?days=${days}`);
        await nextTick();
        this.renderEnergyCharts();
      } catch (e) { this.notify(e.message); }
    },

    async loadAlerts(mode) {
      this.alertFilter = mode;
      const query = mode === 'open' ? '?resolved=false' : '';
      try {
        this.alerts = await this.api(`/api/homes/${this.homeId}/alerts${query}`);
      } catch (e) { this.notify(e.message); }
    },

    async resolve(alert) {
      try {
        await this.api(`/api/alerts/${alert.id}/resolve`, { method: 'POST' });
        await this.loadAlerts(this.alertFilter);
        this.dash.open_alerts = Math.max(0, this.dash.open_alerts - 1);
        this.notify('已标记为处理');
      } catch (e) { this.notify(e.message); }
    },

    async generateOpts() {
      this.loading = true;
      try {
        this.opts = await this.api(`/api/homes/${this.homeId}/optimizations/generate`, { method: 'POST' });
        this.dash.suggestions = this.opts.filter(o => o.status === 'new').length;
        this.notify(`已生成 ${this.opts.length} 条建议`);
      } catch (e) { this.notify(e.message); } finally { this.loading = false; }
    },

    async setOpt(opt, status) {
      try {
        const updated = await this.api(`/api/optimizations/${opt.id}?status=${status}`, { method: 'PATCH' });
        Object.assign(opt, updated);
        this.dash.suggestions = this.opts.filter(o => o.status === 'new').length;
        this.dash.potential_saving_cost = this.opts
          .filter(o => o.status === 'new')
          .reduce((s, o) => s + o.estimated_saving_cost, 0);
        this.notify(status === 'applied' ? '已采纳该建议' : '已忽略该建议');
      } catch (e) { this.notify(e.message); }
    },

    chart(name, el) {
      if (!el) return null;
      const existing = this.charts[name];
      if (existing && existing.getDom() === el) return existing;
      if (existing) { try { existing.dispose(); } catch (e) {} }
      this.charts[name] = echarts.init(el);
      return this.charts[name];
    },

    renderCharts() {
      if (this.page === 'dashboard') this.renderDashboardCharts();
      if (this.page === 'energy') this.renderEnergyCharts();
    },

    renderDashboardCharts() {
      const hours = Array.from({ length: 24 }, (_, i) => i + ':00');
      const power = this.chart('power', this.$refs.powerChart);
      if (power) {
        power.setOption({
          grid: { left: 44, right: 16, top: 24, bottom: 30 },
          tooltip: { trigger: 'axis', valueFormatter: v => v + ' W' },
          xAxis: { type: 'category', data: hours, axisLine: { lineStyle: { color: '#e5e7eb' } }, axisLabel: { color: '#6b7280' } },
          yAxis: { type: 'value', name: 'W', splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#6b7280' } },
          series: [{
            type: 'line', smooth: true, symbol: 'none', data: this.dash.hourly_power,
            lineStyle: { width: 2.5, color: '#2563eb' },
            areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(37,99,235,.28)' }, { offset: 1, color: 'rgba(37,99,235,0)' }]) }
          }]
        }, true);
      }
      const rank = this.chart('rank', this.$refs.rankChart);
      if (rank) {
        const items = (this.dash.device_ranking || []).slice().reverse();
        rank.setOption({
          grid: { left: 90, right: 30, top: 10, bottom: 20 },
          tooltip: { trigger: 'axis', valueFormatter: v => v + ' kWh' },
          xAxis: { type: 'value', splitLine: { lineStyle: { color: '#f1f5f9' } } },
          yAxis: { type: 'category', data: items.map(i => i.name), axisLine: { show: false }, axisTick: { show: false } },
          series: [{ type: 'bar', data: items.map(i => i.energy_kwh), barWidth: 14,
                     itemStyle: { color: '#60a5fa', borderRadius: [0, 6, 6, 0] } }]
        }, true);
      }
    },

    renderEnergyCharts() {
      const daily = this.chart('daily', this.$refs.dailyChart);
      if (daily) {
        daily.setOption({
          grid: { left: 48, right: 16, top: 24, bottom: 30 },
          tooltip: { trigger: 'axis', valueFormatter: v => v + ' kWh' },
          xAxis: { type: 'category', data: this.summary.daily.map(d => d.date.slice(5)),
                   axisLabel: { color: '#6b7280' } },
          yAxis: { type: 'value', splitLine: { lineStyle: { color: '#f1f5f9' } } },
          series: [{ type: 'bar', data: this.summary.daily.map(d => d.energy_kwh), barMaxWidth: 26,
                     itemStyle: { color: '#3b82f6', borderRadius: [6, 6, 0, 0] } }]
        }, true);
      }
      const pie = this.chart('pie', this.$refs.pieChart);
      if (pie) {
        pie.setOption({
          tooltip: { trigger: 'item', formatter: '{b}: {c} kWh ({d}%)' },
          legend: { bottom: 0, icon: 'circle', textStyle: { fontSize: 11 } },
          series: [{
            type: 'pie', radius: ['45%', '68%'], center: ['50%', '44%'],
            avoidLabelOverlap: true, label: { show: false },
            data: this.summary.by_device.slice(0, 6).map(d => ({ name: d.name, value: d.energy_kwh }))
          }]
        }, true);
      }
    },

    renderDetailChart(points) {
      const el = this.$refs.detailChart;
      if (!el) return;
      const chart = this.chart('detail', el);
      chart.setOption({
        grid: { left: 48, right: 20, top: 20, bottom: 30 },
        tooltip: { trigger: 'axis', valueFormatter: v => v + ' W' },
        xAxis: { type: 'category', data: points.map(p => p.ts.slice(11, 16)),
                 axisLabel: { color: '#6b7280', interval: 35 } },
        yAxis: { type: 'value', name: 'W', splitLine: { lineStyle: { color: '#f1f5f9' } } },
        series: [{ type: 'line', smooth: true, symbol: 'none', data: points.map(p => p.power_w),
                   lineStyle: { color: '#10b981', width: 2 }, areaStyle: { color: 'rgba(16,185,129,.12)' } }]
      }, true);
    }
  },

  async mounted() {
    if (this.token) {
      try { await this.boot(); }
      catch (e) { this.logout(); }
    }
    window.addEventListener('resize', () => {
      Object.values(this.charts).forEach(c => c && c.resize && c.resize());
    });
  }
}).mount('#app');
