/**
 * FreemobileSms config component
 * Handle freemobilesms configuration
 */
angular
.module('Cleep')
.directive('freemobilesmsConfigComponent', ['toastService', 'freemobilesmsService', 'cleepService',
function(toast, freemobilesmsService, cleepService) {

    const freemobilesmsController = function() {
        const self = this;
        self.tabIndex = 'setup';
        self.userid = '';
        self.apikey = '';
        self.hasCredentials = false;
        self.loading = false;
        self.loadingConfig = true;
        self.helpSteps = [
            'Open your Free Mobile account (mobile.free.fr/moncompte)',
            'Go to Mon forfait mobile → Mes options → Notifications par SMS',
            'Enable the option and copy the 8-digit user id + API key',
            'Paste them in Setup, save, then Send test',
        ];

        self.$onInit = function() {
            self.__reloadConfig();
        };

        self.canSave = function() {
            const userid = String(self.userid || '').trim();
            if (!/^\d{8}$/.test(userid)) {
                return false;
            }
            // First-time setup needs an API key; later saves may leave it blank.
            return self.hasCredentials || String(self.apikey || '').trim().length > 0;
        };

        self.__reloadConfig = function() {
            self.loadingConfig = true;
            return cleepService.getModuleConfig('freemobilesms')
                .then(function(config) {
                    self.__loadFromConfig(config);
                    return config;
                })
                .finally(function() {
                    self.loadingConfig = false;
                });
        };

        self.__loadFromConfig = function(config) {
            self.userid = (config && config.userid) || '';
            // API key is never returned by the backend
            self.apikey = '';
            self.hasCredentials = !!(config && config.configured);
        };

        self.setCredentials = function() {
            const userid = String(self.userid || '').trim();
            if (!/^\d{8}$/.test(userid)) {
                toast.error('User id must be exactly 8 digits');
                return;
            }
            if (!self.hasCredentials && !String(self.apikey || '').trim()) {
                toast.error('Please fill the API key');
                return;
            }

            self.loading = true;
            freemobilesmsService.setCredentials(userid, self.apikey)
                .then(function(resp) {
                    if (resp && resp.error) {
                        return null;
                    }
                    return self.__reloadConfig();
                })
                .then(function(config) {
                    if (!config) {
                        return;
                    }
                    toast.success('Configuration saved. Use Send test to validate.');
                })
                .finally(function() {
                    self.loading = false;
                });
        };

        self.test = function() {
            if (!self.hasCredentials) {
                toast.error('Please save credentials first');
                return;
            }
            self.loading = true;
            freemobilesmsService.test()
                .then(function(resp) {
                    if (resp && resp.error) {
                        return;
                    }
                    toast.success('SMS sent. Check your phone.');
                })
                .finally(function() {
                    self.loading = false;
                });
        };
    };

    return {
        templateUrl: 'freemobilesms.config.html',
        replace: true,
        scope: true,
        controller: freemobilesmsController,
        controllerAs: '$ctrl',
    };
}]);
