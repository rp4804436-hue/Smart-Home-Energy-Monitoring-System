/**
 * Smart Home Energy Monitoring System - Production Edge Firmware
 * Microarchitecture: ESP32 DevKitC
 * Framework: Arduino Core Framework
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>

// --- LOCAL TELEMETRY AND METRICS DEFINITIONS ---
const char* TARGET_SSID           = "WIFI_ROUTER_SSID";
const char* TARGET_PASSPHRASE     = "SECRET_ROUTER_PASSWORD";
const char* METRICS_ENDPOINT      = "http://api.thingspeak.com/update";
String API_WRITE_IDENTIFIER       = "THINGSPEAK_CHANNEL_WRITE_KEY";

// --- HARDWARE INTERACTION MAP ---
const int PIN_ANALOG_CLAMP        = 34;   // Ingestion Pin for conditioned current input
const int PIN_ISOLATION_RELAY     = 25;   // Drives the safety isolation circuit breaker
const int PIN_AUDIO_BUZZER        = 26;   // Drives high-frequency audible sirens
const int PIN_DIAGNOSTIC_LED      = 27;   // Status indicator LED

// --- HARDWARE CALIBRATION VECTOR CONFIGURATIONS ---
const float OPERATING_LINE_VOLTS  = 230.0;  // Standard reference line potential voltage
const float VALUE_ADC_MAX_COUNTS  = 4095.0; // 12-bit Analog-to-Digital Converter maximum scale
const float MICROCONTROLLER_VCC   = 3.3;    // Hardware operating rail reference voltage
const float AMP_SCALING_RATIO     = 30.0;   // Calibration factor for current sensor signal mapping
const float SURGE_THRESHOLD_AMPS  = 25.0;   // Absolute maximum safe operating current load

// --- PERSISTENT CALCULATED ENERGY METRICS ---
double aggregated_energy_usage_wh = 0.0;
unsigned long time_marker_last_execution_ms = 0;
const unsigned long POLLING_STRETCH_MS = 10000; // 10-second cloud sync loop interval

/**
 * Validates connection routes to local infrastructure networks.
 */
void initialize_network_infrastructure() {
    Serial.print("[Firmware Network] Initializing linkage payload path to: ");
    Serial.println(TARGET_SSID);
    WiFi.begin(TARGET_SSID, TARGET_PASSPHRASE);
    
    int internal_retry_tracker = 0;
    while (WiFi.status() != WL_CONNECTED && internal_retry_tracker < 25) {
        delay(500);
        Serial.print(".");
        digitalWrite(PIN_DIAGNOSTIC_LED, !digitalRead(PIN_DIAGNOSTIC_LED));
        internal_retry_tracker++;
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        Serial.println("\n[Firmware Network] Linkage complete. Assigned node IP point:");
        Serial.println(WiFi.localIP());
        digitalWrite(PIN_DIAGNOSTIC_LED, HIGH);
    } else {
        Serial.println("\n[Firmware Warning] Connection timeout. Operating in standalone edge tracking mode.");
    }
}

/**
 * Samples high-frequency waveform inputs to calculate the true RMS current draw.
 */
float extract_circuit_true_rms() {
    long summation_of_squares = 0;
    int measurement_sample_ticks = 0;
    unsigned long process_window_start_ms = millis();
    
    // Sample continuous waves over a 200 millisecond window
    while ((millis() - process_window_start_ms) < 200) {
        int raw_analog_count = analogRead(PIN_ANALOG_CLAMP);
        
        // Convert the raw 12-bit count value to its proportional voltage level
        float measured_sample_volts = (raw_analog_count / VALUE_ADC_MAX_COUNTS) * MICROCONTROLLER_VCC;
        
        // Remove the 1.65V mid-bias shift to find the true zero point
        float true_unbiased_volts = measured_sample_volts - 1.65;
        
        // Convert voltage value to its corresponding measured current value
        float current_load_amps = true_unbiased_volts * AMP_SCALING_RATIO;
        
        summation_of_squares += (current_load_amps * current_load_amps);
        measurement_sample_ticks++;
    }
    
    float mathematical_mean_square = (float)summation_of_squares / measurement_sample_ticks;
    return sqrt(mathematical_mean_square);
}

/**
 * Packs metrics into JSON payloads and uploads them to the cloud platform.
 */
void dispatch_cloud_payload(float v, float i, float p, double wh) {
    if (WiFi.status() != WL_CONNECTED) return;
    
    HTTPClient http_engine;
    String request_string = String(METRICS_ENDPOINT) + "?api_key=" + API_WRITE_IDENTIFIER
                          + "&field1=" + String(v, 2)
                          + "&field2=" + String(i, 2)
                          + "&field3=" + String(p, 2)
                          + "&field4=" + String(wh, 5);
                          
    http_engine.begin(request_string);
    int telemetry_server_response_code = http_engine.GET();
    
    if (telemetry_server_response_code > 0) {
        Serial.print("[Firmware Cloud Cloud Outbound] Sync success. Status code response: ");
        Serial.println(telemetry_server_response_code);
    } else {
        Serial.println("[Firmware Error] Failed to stream telemetry point package to destination host.");
    }
    http_engine.end();
}

void setup() {
    Serial.begin(115200);
    analogReadResolution(12);
    
    pinMode(PIN_ANALOG_CLAMP, INPUT);
    pinMode(PIN_ISOLATION_RELAY, OUTPUT);
    pinMode(PIN_AUDIO_BUZZER, OUTPUT);
    pinMode(PIN_DIAGNOSTIC_LED, OUTPUT);
    
    // Establish normal initial safe operating states
    digitalWrite(PIN_ISOLATION_RELAY, LOW); 
    digitalWrite(PIN_AUDIO_BUZZER, LOW);
    
    initialize_network_infrastructure();
    time_marker_last_execution_ms = millis();
}

void loop() {
    float local_calculated_rms_current = extract_circuit_true_rms();
    float active_calculated_power_watts = OPERATING_LINE_VOLTS * local_calculated_rms_current;
    
    unsigned long internal_time_marker_ms = millis();
    double hour_integration_time_delta = (internal_time_marker_ms - time_marker_last_execution_ms) / 3600000.0;
    
    if (local_calculated_rms_current > 0.04) {
        aggregated_energy_usage_wh += (active_calculated_power_watts * hour_integration_time_delta);
    }
    
    // Monitor for overcurrent surge events
    if (local_calculated_rms_current > SURGE_THRESHOLD_AMPS) {
        digitalWrite(PIN_ISOLATION_RELAY, HIGH); // Disconnect load circuit for safety
        digitalWrite(PIN_AUDIO_BUZZER, HIGH);    // Sound alarm buzzer
        Serial.println("\n[CRITICAL HARDWARE SURGE] EXCEEDED AMPS LIMIT. RELAY SHUTDOWN IMMINENT.");
    }
    
    // Periodically sync telemetry data to the cloud
    if (internal_time_marker_ms - time_marker_last_execution_ms >= POLLING_STRETCH_MS) {
        Serial.print("[Metrics Log Node] Output Real-Time Current Level: "); 
        Serial.print(local_calculated_rms_current); 
        Serial.println(" Amps");
        
        dispatch_cloud_payload(OPERATING_LINE_VOLTS, local_calculated_rms_current, active_calculated_power_watts, aggregated_energy_usage_wh);
        time_marker_last_execution_ms = internal_time_marker_ms;
    }
    
    delay(1000); // 1-second delay between loop iterations
}