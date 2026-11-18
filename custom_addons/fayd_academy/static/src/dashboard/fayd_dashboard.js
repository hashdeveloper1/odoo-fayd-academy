import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const BOOKING_STATE_MAP = {
    new: { label: "جديد", cls: "gold" },
    contacted: { label: "تم التواصل", cls: "info" },
    scheduled: { label: "تم تحديد الموعد", cls: "primary" },
    enrolled: { label: "تم التسجيل", cls: "ok" },
    closed: { label: "مغلق", cls: "muted" },
};

const SESSION_STATE_MAP = {
    scheduled: { label: "مجدولة", cls: "info" },
    completed: { label: "مكتملة", cls: "ok" },
    absent: { label: "غائب", cls: "danger" },
    cancelled: { label: "ملغاة", cls: "muted" },
};

const RATING_MAP = {
    excellent: { label: "ممتاز", cls: "ok" },
    very_good: { label: "جيد جداً", cls: "primary" },
    good: { label: "جيد", cls: "gold" },
    needs_practice: { label: "يحتاج مراجعة", cls: "danger" },
};

export class FaydAcademyDashboard extends Component {
    props = useProps(standardActionServiceProps);
    static template = "fayd_academy.FaydAcademyDashboard";

    state = proxy({
        loading: true,
        academyName: "أكاديمية فيض",
        students: 0,
        teachers: 0,
        enrollments: 0,
        sessions: 0,
        reports: 0,
        awards: 0,
        newBookings: 0,
        totalBookings: 0,
        recentStudents: [],
        recentBookings: [],
        upcomingSessions: [],
        recentReports: [],
        trackStats: [],
    });

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        onWillStart(async () => {
            await this.refreshData();
        });
    }

    async refreshData() {
        this.state.loading = true;
        try {
            const [
                settings,
                students,
                teachers,
                enrollments,
                sessions,
                reports,
                awards,
                newBookings,
                totalBookings,
                recentStudents,
                recentBookings,
                upcomingSessions,
                recentReports,
                tracks,
                allEnrollments,
            ] = await Promise.all([
                this.orm.searchRead("fayd.settings", [], ["name"], { limit: 1 }),
                this.orm.searchCount("fayd.student", [["state", "=", "active"]]),
                this.orm.searchCount("fayd.teacher", [["state", "=", "active"]]),
                this.orm.searchCount("fayd.enrollment", [["state", "=", "active"]]),
                this.orm.searchCount("fayd.session", []),
                this.orm.searchCount("fayd.session.report", []),
                this.orm.searchCount("fayd.student.achievement", []),
                this.orm.searchCount("fayd.booking", [["state", "=", "new"]]),
                this.orm.searchCount("fayd.booking", []),
                this.orm.searchRead(
                    "fayd.student",
                    [],
                    ["name", "student_code", "overall_progress", "points_total", "guardian_id"],
                    { limit: 6, order: "id desc" }
                ),
                this.orm.searchRead(
                    "fayd.booking",
                    [],
                    ["name", "guardian_name", "child_name", "phone", "track_id", "state"],
                    { limit: 6, order: "id desc" }
                ),
                this.orm.searchRead(
                    "fayd.session",
                    [],
                    ["name", "student_id", "teacher_id", "scheduled_at", "state"],
                    { limit: 6, order: "scheduled_at desc, id desc" }
                ),
                this.orm.searchRead(
                    "fayd.session.report",
                    [],
                    ["student_id", "teacher_id", "rating", "score", "submitted_at", "is_locked"],
                    { limit: 6, order: "submitted_at desc, id desc" }
                ),
                this.orm.searchRead("fayd.track", [["active", "=", true]], ["name", "code", "total_nodes", "accent_color"], { order: "sequence asc" }),
                this.orm.searchRead("fayd.enrollment", [["state", "=", "active"]], ["track_id", "progress_pct"]),
            ]);

            if (settings.length && settings[0].name) {
                this.state.academyName = settings[0].name;
            }
            this.state.students = students;
            this.state.teachers = teachers;
            this.state.enrollments = enrollments;
            this.state.sessions = sessions;
            this.state.reports = reports;
            this.state.awards = awards;
            this.state.newBookings = newBookings;
            this.state.totalBookings = totalBookings;
            this.state.recentStudents = recentStudents;
            this.state.recentBookings = recentBookings.map((b) => ({
                ...b,
                stateInfo: BOOKING_STATE_MAP[b.state] || { label: b.state, cls: "muted" },
                trackName: b.track_id ? b.track_id[1] : "—",
            }));
            this.state.upcomingSessions = upcomingSessions.map((s) => ({
                ...s,
                studentName: s.student_id ? s.student_id[1] : "—",
                teacherName: s.teacher_id ? s.teacher_id[1] : "—",
                dateLabel: s.scheduled_at ? String(s.scheduled_at).slice(0, 16) : "—",
                stateInfo: SESSION_STATE_MAP[s.state] || { label: s.state, cls: "muted" },
            }));
            this.state.recentReports = recentReports.map((r) => ({
                ...r,
                studentName: r.student_id ? r.student_id[1] : "—",
                teacherName: r.teacher_id ? r.teacher_id[1] : "—",
                ratingInfo: RATING_MAP[r.rating] || { label: r.rating, cls: "muted" },
            }));

            const formatNodes = (n) => {
                if (n === 1) return "محطة تعليمية واحدة";
                if (n === 2) return "محطتان تعليميتان";
                if (n >= 3 && n <= 10) return `${n} محطات تعليمية`;
                return `${n} محطة تعليمية`;
            };

            this.state.trackStats = tracks.map((t) => {
                const enrs = allEnrollments.filter((e) => e.track_id && e.track_id[0] === t.id);
                const avg = enrs.length
                    ? Math.round(enrs.reduce((acc, e) => acc + (e.progress_pct || 0), 0) / enrs.length)
                    : 0;
                const nodes = t.total_nodes || 0;
                return {
                    id: t.id,
                    name: t.name,
                    code: t.code,
                    totalNodes: nodes,
                    nodesLabel: formatNodes(nodes),
                    activeCount: enrs.length,
                    avgProgress: avg,
                    color: t.accent_color || "#b68834",
                };
            });
        } finally {
            this.state.loading = false;
        }
    }

    openModel(resModel, name, extraViews = null) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: resModel,
            views: extraViews || [[false, "list"], [false, "form"]],
        });
    }

    openRecord(resModel, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: resModel,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    createRecord(resModel, name) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: resModel,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("fayd_academy_dashboard", FaydAcademyDashboard);
