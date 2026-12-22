#pragma once

#include <string>
#include <utility>
#include <vector>

#include "esphome/core/component.h"
#include "esphome/core/log.h"
#include "esphome/components/text_sensor/text_sensor.h"

namespace esphome::mqtt_subscribe {

class MQTTSubscribeTextSensor : public text_sensor::TextSensor, public Component {};

// No network: holds the topic of every subscribed text sensor and feeds them on demand.
class HostMqttClient : public Component {
 public:
  void set_connected(bool connected) { this->connected_ = connected; }
  bool is_connected() const { return this->connected_; }

  void add_subscriber(const std::string &topic, MQTTSubscribeTextSensor *sensor) {
    this->subscribers_.emplace_back(topic, sensor);
  }

  // Delivers a payload as if it had arrived on the topic. Returns the number of sensors fed.
  int inject(const std::string &topic, const std::string &payload) {
    int fed = 0;
    for (auto &s : this->subscribers_) {
      if (s.first == topic) {
        s.second->publish_state(payload);
        fed++;
      }
    }
    if (fed == 0)
      ESP_LOGV("host_mqtt", "No subscriber for %s", topic.c_str());
    return fed;
  }

  bool publish(const std::string &topic, const std::string &payload) {
    ESP_LOGI("host_mqtt", "publish %s %s (not sent)", topic.c_str(), payload.c_str());
    return true;
  }

 protected:
  bool connected_{true};
  std::vector<std::pair<std::string, MQTTSubscribeTextSensor *>> subscribers_;
};

}  // namespace esphome::mqtt_subscribe
