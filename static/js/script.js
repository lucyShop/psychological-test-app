// 通用工具函数
class PsyTestUtils {
    // 防抖函数
    static debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // 节流函数
    static throttle(func, limit) {
        let inThrottle;
        return function executedFunction(...args) {
            if (!inThrottle) {
                func(...args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }

    // 格式化时间
    static formatTime(date) {
        return new Date(date).toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    // 计算百分比
    static calculatePercentage(value, total) {
        return total > 0 ? Math.round((value / total) * 100) : 0;
    }

    // 深拷贝
    static deepClone(obj) {
        return JSON.parse(JSON.stringify(obj));
    }

    // 生成随机ID
    static generateId() {
        return Math.random().toString(36).substr(2, 9);
    }
}

// 表单验证
class FormValidator {
    constructor(formId) {
        this.form = document.getElementById(formId);
        this.init();
    }

    init() {
        this.form.addEventListener('submit', (e) => this.validateForm(e));
    }

    validateForm(e) {
        const inputs = this.form.querySelectorAll('[required]');
        let isValid = true;
        let firstInvalid = null;

        inputs.forEach(input => {
            if (!this.validateField(input)) {
                isValid = false;
                if (!firstInvalid) firstInvalid = input;
            }
        });

        if (!isValid) {
            e.preventDefault();
            if (firstInvalid) {
                firstInvalid.focus();
                firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }

        return isValid;
    }

    validateField(field) {
        const value = field.value.trim();
        let isValid = true;

        // 清除之前的错误信息
        this.clearError(field);

        // 必填验证
        if (field.required && !value) {
            this.showError(field, '此项为必填项');
            isValid = false;
        }

        // 邮箱验证
        if (field.type === 'email' && value) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(value)) {
                this.showError(field, '请输入有效的邮箱地址');
                isValid = false;
            }
        }

        // 数字范围验证
        if (field.type === 'number' && value) {
            const numValue = parseFloat(value);
            if (field.min && numValue < parseFloat(field.min)) {
                this.showError(field, `最小值不能小于 ${field.min}`);
                isValid = false;
            }
            if (field.max && numValue > parseFloat(field.max)) {
                this.showError(field, `最大值不能超过 ${field.max}`);
                isValid = false;
            }
        }

        // 密码强度验证
        if (field.name === 'password' && value) {
            if (value.length < 6) {
                this.showError(field, '密码长度至少为6位');
                isValid = false;
            }
        }

        return isValid;
    }

    showError(field, message) {
        field.classList.add('error');

        let errorElement = field.parentNode.querySelector('.error-message');
        if (!errorElement) {
            errorElement = document.createElement('div');
            errorElement.className = 'error-message';
            field.parentNode.appendChild(errorElement);
        }

        errorElement.textContent = message;
    }

    clearError(field) {
        field.classList.remove('error');
        const errorElement = field.parentNode.querySelector('.error-message');
        if (errorElement) {
            errorElement.remove();
        }
    }
}

// 测试进度管理
class TestProgress {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.currentQuestion = 0;
        this.totalQuestions = 0;
        this.init();
    }

    init() {
        this.totalQuestions = document.querySelectorAll('.question-card').length;
        this.updateProgress();
        this.setupEventListeners();
    }

    setupEventListeners() {
        // 监听答案选择
        document.querySelectorAll('input[type="radio"], input[type="checkbox"]').forEach(input => {
            input.addEventListener('change', () => this.updateProgress());
        });

        // 监听滚动
        window.addEventListener('scroll', PsyTestUtils.throttle(() => this.updateCurrentQuestion(), 200));
    }

    updateProgress() {
        const answered = document.querySelectorAll('input:checked').length;
        const progress = PsyTestUtils.calculatePercentage(answered, this.totalQuestions);

        // 更新进度条
        const progressBar = this.container.querySelector('.progress-bar');
        const progressText = this.container.querySelector('.progress-text');

        if (progressBar) progressBar.style.width = `${progress}%`;
        if (progressText) progressText.textContent = `${progress}% 完成`;

        // 更新按钮状态
        this.updateButtonState(answered);
    }

    updateCurrentQuestion() {
        const questions = document.querySelectorAll('.question-card');
        const viewportHeight = window.innerHeight;
        const scrollTop = window.scrollY;

        let currentIndex = 0;
        let minDistance = Infinity;

        questions.forEach((question, index) => {
            const rect = question.getBoundingClientRect();
            const distance = Math.abs(rect.top);

            if (distance < minDistance) {
                minDistance = distance;
                currentIndex = index;
            }
        });

        this.currentQuestion = currentIndex;
        this.updateNavigation();
    }

    updateNavigation() {
        // 更新导航指示器
        const navDots = this.container.querySelectorAll('.nav-dot');
        navDots.forEach((dot, index) => {
            dot.classList.toggle('active', index === this.currentQuestion);
            dot.classList.toggle('answered', this.isQuestionAnswered(index));
        });
    }

    isQuestionAnswered(index) {
        const question = document.querySelectorAll('.question-card')[index];
        if (!question) return false;
        return question.querySelector('input:checked') !== null;
    }

    updateButtonState(answered) {
        const submitButton = document.querySelector('#submitTest');
        if (submitButton) {
            submitButton.disabled = answered < this.totalQuestions;
            submitButton.classList.toggle('disabled', answered < this.totalQuestions);
        }
    }

    goToQuestion(index) {
        const questions = document.querySelectorAll('.question-card');
        if (questions[index]) {
            questions[index].scrollIntoView({ behavior: 'smooth', block: 'start' });
            this.currentQuestion = index;
            this.updateNavigation();
        }
    }
}

// 本地存储管理
class StorageManager {
    static PREFIX = 'psytest_';

    static set(key, value) {
        try {
            const data = JSON.stringify(value);
            localStorage.setItem(this.PREFIX + key, data);
            return true;
        } catch (error) {
            console.error('LocalStorage设置失败:', error);
            return false;
        }
    }

    static get(key, defaultValue = null) {
        try {
            const data = localStorage.getItem(this.PREFIX + key);
            return data ? JSON.parse(data) : defaultValue;
        } catch (error) {
            console.error('LocalStorage获取失败:', error);
            return defaultValue;
        }
    }

    static remove(key) {
        localStorage.removeItem(this.PREFIX + key);
    }

    static clear() {
        Object.keys(localStorage).forEach(key => {
            if (key.startsWith(this.PREFIX)) {
                localStorage.removeItem(key);
            }
        });
    }

    // 保存测试进度
    static saveTestProgress(testId, answers) {
        const key = `test_${testId}_progress`;
        return this.set(key, {
            testId,
            answers,
            timestamp: Date.now(),
            expires: Date.now() + (7 * 24 * 60 * 60 * 1000) // 7天后过期
        });
    }

    // 获取测试进度
    static getTestProgress(testId) {
        const data = this.get(`test_${testId}_progress`);
        if (data && data.expires > Date.now()) {
            return data;
        }
        this.remove(`test_${testId}_progress`);
        return null;
    }

    // 保存测试草稿
    static saveTestDraft(testData) {
        const key = `test_draft_${testData.id || PsyTestUtils.generateId()}`;
        return this.set(key, {
            ...testData,
            savedAt: Date.now()
        });
    }

    // 获取所有草稿
    static getAllDrafts() {
        const drafts = [];
        Object.keys(localStorage).forEach(key => {
            if (key.startsWith(this.PREFIX + 'test_draft_')) {
                const draft = this.get(key.replace(this.PREFIX, ''));
                if (draft) drafts.push(draft);
            }
        });
        return drafts.sort((a, b) => b.savedAt - a.savedAt);
    }
}

// 动画效果
class Animator {
    static fadeIn(element, duration = 300) {
        element.style.opacity = 0;
        element.style.display = 'block';

        let start = null;
        const animate = (timestamp) => {
            if (!start) start = timestamp;
            const progress = timestamp - start;
            const opacity = Math.min(progress / duration, 1);

            element.style.opacity = opacity;

            if (progress < duration) {
                window.requestAnimationFrame(animate);
            }
        };

        window.requestAnimationFrame(animate);
    }

    static fadeOut(element, duration = 300) {
        let start = null;
        const animate = (timestamp) => {
            if (!start) start = timestamp;
            const progress = timestamp - start;
            const opacity = 1 - Math.min(progress / duration, 1);

            element.style.opacity = opacity;

            if (progress < duration) {
                window.requestAnimationFrame(animate);
            } else {
                element.style.display = 'none';
            }
        };

        window.requestAnimationFrame(animate);
    }

    static slideDown(element, duration = 300) {
        element.style.height = '0';
        element.style.overflow = 'hidden';
        element.style.display = 'block';

        const fullHeight = element.scrollHeight;
        let start = null;

        const animate = (timestamp) => {
            if (!start) start = timestamp;
            const progress = timestamp - start;
            const height = Math.min(progress / duration, 1) * fullHeight;

            element.style.height = height + 'px';

            if (progress < duration) {
                window.requestAnimationFrame(animate);
            } else {
                element.style.height = 'auto';
            }
        };

        window.requestAnimationFrame(animate);
    }

    static slideUp(element, duration = 300) {
        const fullHeight = element.scrollHeight;
        element.style.height = fullHeight + 'px';
        element.style.overflow = 'hidden';

        let start = null;
        const animate = (timestamp) => {
            if (!start) start = timestamp;
            const progress = timestamp - start;
            const height = fullHeight * (1 - Math.min(progress / duration, 1));

            element.style.height = height + 'px';

            if (progress < duration) {
                window.requestAnimationFrame(animate);
            } else {
                element.style.display = 'none';
                element.style.height = '';
            }
        };

        window.requestAnimationFrame(animate);
    }
}

// 通知系统
class NotificationSystem {
    static show(message, type = 'info', duration = 3000) {
        // 创建通知容器
        let container = document.getElementById('notification-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notification-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 9999;
                display: flex;
                flex-direction: column;
                gap: 10px;
            `;
            document.body.appendChild(container);
        }

        // 创建通知
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <i class="fas fa-${this.getIcon(type)}"></i>
                <span>${message}</span>
            </div>
            <button class="notification-close" onclick="this.parentElement.remove()">
                <i class="fas fa-times"></i>
            </button>
        `;

        notification.style.cssText = `
            background: ${this.getBackgroundColor(type)};
            color: white;
            padding: 15px 20px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            display: flex;
            align-items: center;
            justify-content: space-between;
            min-width: 300px;
            max-width: 400px;
            animation: slideInRight 0.3s ease;
        `;

        // 添加动画
        const style = document.createElement('style');
        style.textContent = `
            @keyframes slideInRight {
                from {
                    transform: translateX(100%);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            .notification-content {
                display: flex;
                align-items: center;
                gap: 10px;
                flex: 1;
            }
            .notification-close {
                background: none;
                border: none;
                color: white;
                cursor: pointer;
                opacity: 0.8;
                transition: opacity 0.3s;
                margin-left: 10px;
            }
            .notification-close:hover {
                opacity: 1;
            }
        `;
        document.head.appendChild(style);

        container.appendChild(notification);

        // 自动移除
        if (duration > 0) {
            setTimeout(() => {
                if (notification.parentElement) {
                    notification.style.animation = 'slideOutRight 0.3s ease forwards';
                    setTimeout(() => notification.remove(), 300);
                }
            }, duration);
        }

        return notification;
    }

    static getIcon(type) {
        const icons = {
            success: 'check-circle',
            error: 'exclamation-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    static getBackgroundColor(type) {
        const colors = {
            success: 'linear-gradient(135deg, #28a745 0%, #20c997 100%)',
            error: 'linear-gradient(135deg, #dc3545 0%, #fd7e14 100%)',
            warning: 'linear-gradient(135deg, #ffc107 0%, #fd7e14 100%)',
            info: 'linear-gradient(135deg, #17a2b8 0%, #0dcaf0 100%)'
        };
        return colors[type] || 'linear-gradient(135deg, #17a2b8 0%, #0dcaf0 100%)';
    }
}

// 图片懒加载
class LazyLoader {
    constructor() {
        this.observer = null;
        this.init();
    }

    init() {
        if ('IntersectionObserver' in window) {
            this.observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        img.src = img.dataset.src;
                        img.classList.remove('lazy');
                        this.observer.unobserve(img);
                    }
                });
            }, {
                rootMargin: '50px 0px',
                threshold: 0.01
            });

            document.querySelectorAll('img.lazy').forEach(img => {
                this.observer.observe(img);
            });
        } else {
            // 不支持IntersectionObserver的回退方案
            this.loadImagesFallback();
        }
    }

    loadImagesFallback() {
        document.querySelectorAll('img.lazy').forEach(img => {
            img.src = img.dataset.src;
            img.classList.remove('lazy');
        });
    }

    addImage(img) {
        if (this.observer) {
            this.observer.observe(img);
        } else {
            img.src = img.dataset.src;
            img.classList.remove('lazy');
        }
    }
}

// 页面初始化
document.addEventListener('DOMContentLoaded', function() {
    // 初始化懒加载
    const lazyLoader = new LazyLoader();

    // 初始化表单验证
    const forms = document.querySelectorAll('form[data-validate]');
    forms.forEach(form => {
        if (form.id) {
            new FormValidator(form.id);
        }
    });

    // 初始化测试进度管理
    if (document.getElementById('testProgress')) {
        const testProgress = new TestProgress('testProgress');
    }

    // 添加CSS动画
    const style = document.createElement('style');
    style.textContent = `
        .fade-in {
            animation: fadeIn 0.5s ease;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .pulse {
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.05); }
            100% { transform: scale(1); }
        }
        
        .shake {
            animation: shake 0.5s;
        }
        
        @keyframes shake {
            0%, 100% { transform: translateX(0); }
            10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
            20%, 40%, 60%, 80% { transform: translateX(5px); }
        }
        
        .error {
            border-color: #dc3545 !important;
        }
        
        .error-message {
            color: #dc3545;
            font-size: 0.85rem;
            margin-top: 0.25rem;
        }
        
        .disabled {
            opacity: 0.6;
            cursor: not-allowed !important;
        }
        
        .nav-dots {
            display: flex;
            gap: 0.5rem;
            justify-content: center;
            margin: 2rem 0;
        }
        
        .nav-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #e9ecef;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .nav-dot.active {
            background: #667eea;
            transform: scale(1.2);
        }
        
        .nav-dot.answered {
            background: #28a745;
        }
    `;
    document.head.appendChild(style);

    // 全局错误处理
    window.addEventListener('error', function(e) {
        console.error('发生错误:', e.error);
        NotificationSystem.show('系统出现错误，请刷新页面重试', 'error');
    });

    // 页面离开提示
    window.addEventListener('beforeunload', function(e) {
        const hasUnsavedChanges = document.querySelectorAll('form input:checked, form textarea').length > 0;
        if (hasUnsavedChanges) {
            e.preventDefault();
            e.returnValue = '您有未保存的更改，确定要离开吗？';
        }
    });

    // 添加返回顶部按钮
    const backToTop = document.createElement('button');
    backToTop.id = 'backToTop';
    backToTop.innerHTML = '<i class="fas fa-chevron-up"></i>';
    backToTop.style.cssText = `
        position: fixed;
        bottom: 30px;
        right: 30px;
        width: 50px;
        height: 50px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 50%;
        cursor: pointer;
        display: none;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        z-index: 1000;
        transition: all 0.3s;
    `;
    document.body.appendChild(backToTop);

    backToTop.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    window.addEventListener('scroll', () => {
        backToTop.style.display = window.scrollY > 500 ? 'flex' : 'none';
    });

    // 主题切换
    const themeToggle = document.createElement('button');
    themeToggle.id = 'themeToggle';
    themeToggle.innerHTML = '<i class="fas fa-moon"></i>';
    themeToggle.title = '切换主题';
    themeToggle.style.cssText = `
        position: fixed;
        bottom: 90px;
        right: 30px;
        width: 50px;
        height: 50px;
        background: #f8f9fa;
        color: #333;
        border: 1px solid #e9ecef;
        border-radius: 50%;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        z-index: 1000;
        transition: all 0.3s;
    `;
    document.body.appendChild(themeToggle);

    themeToggle.addEventListener('click', () => {
        document.body.classList.toggle('dark-theme');
        const icon = themeToggle.querySelector('i');
        if (document.body.classList.contains('dark-theme')) {
            icon.className = 'fas fa-sun';
            localStorage.setItem('theme', 'dark');
        } else {
            icon.className = 'fas fa-moon';
            localStorage.setItem('theme', 'light');
        }
    });

    // 加载保存的主题
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        themeToggle.querySelector('i').className = 'fas fa-sun';
    }
});

// 导出全局对象
window.PsyTest = {
    Utils: PsyTestUtils,
    Storage: StorageManager,
    Animator: Animator,
    Notification: NotificationSystem,
    Validator: FormValidator,
    Progress: TestProgress
};

// 全局帮助函数
window.showSuccess = (message) => NotificationSystem.show(message, 'success');
window.showError = (message) => NotificationSystem.show(message, 'error');
window.showWarning = (message) => NotificationSystem.show(message, 'warning');
window.showInfo = (message) => NotificationSystem.show(message, 'info');

// 复制到剪贴板
window.copyToClipboard = async (text) => {
    try {
        await navigator.clipboard.writeText(text);
        NotificationSystem.show('已复制到剪贴板', 'success');
        return true;
    } catch (err) {
        console.error('复制失败:', err);
        NotificationSystem.show('复制失败，请手动复制', 'error');
        return false;
    }
};