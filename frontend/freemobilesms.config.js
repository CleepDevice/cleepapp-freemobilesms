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
        self.userid = '';
        self.apikey = '';
        self.hasCredentials = false;
        self.loading = false;

        self.$onInit = function() {
            self.__reloadConfig();
        };

        self.__reloadConfig = function() {
            return cleepService.getModuleConfig('freemobilesms')
                .then(function(config) {
                    self.__loadFromConfig(config);
                    return config;
                });
        };

        self.__loadFromConfig = function(config) {
            self.userid = (config && config.userid) || '';
            // API key is never returned by the backend
            self.apikey = '';
            self.hasCredentials = !!(config && config.configured);
        };

        self.setCredentials = function() {
            if (!self.userid) {
                toast.error('Please fill the user id');
                return;
            }
            self.loading = true;
            freemobilesmsService.setCredentials(self.userid, self.apikey)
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
