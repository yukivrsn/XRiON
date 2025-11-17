using System.Collections.Generic;
using UnityEngine;
using UnityEngine.XR.Hands;
using UnityEngine.XR;

[DisallowMultipleComponent]
public class HandRoverAdvanced : MonoBehaviour
{
    [Header("References")]
    public RoverController rover;
    public PassthroughToggle passthrough;
    public Camera xrCamera;

    [Header("Gesture Settings")]
    public float pinchThreshold = 0.70f;
    public float doublePinchWindow = 0.5f;
    public float fistThreshold = 0.05f;
    public float pointExtendThreshold = 0.06f;
    public float palmUpDotThreshold = 0.5f;
    public float palmDownDotThreshold = -0.5f;
    public float steerSensitivity = 0.15f;
    public float speedStepPalm = 10f;

    XRHandSubsystem handSubsystem;

    float lastDoublePinchTime = -10f;
    bool roverEnabled = true;
    float localSpeed = 70f;
    float lastPalmActionTime = 0f;
    float palmActionCooldown = 0.12f;




    //Changing the script*******************************************************************

    //void Update()
    //{
    //    if (ControlModeManager.CurrentMode != ControlMode.HandTracking)
    //        return;

    //    DetectHandGestures();
    //}

    void Update()
    {
        // 1. Stop if hands should NOT control rover
        if (ControlModeManager.CurrentMode != ControlMode.HandTracking)
            return;

        // 2. Stop if hands not loaded
        if (handSubsystem == null)
            return;

        // 3. Get hands
        var left = handSubsystem.leftHand;
        var right = handSubsystem.rightHand;

        // 4. Process gestures
        ProcessHand(right, true);   // right hand
        ProcessHand(left, false);   // left hand
    }




    // ---------------------------------------------------------------
    void Start()
    {
        if (xrCamera == null)
            xrCamera = Camera.main;

        // ---------------- UNITY 6 SUBSYSTEM INITIALIZATION ----------------
        List<XRHandSubsystemDescriptor> descriptors = new List<XRHandSubsystemDescriptor>();
        SubsystemManager.GetSubsystemDescriptors(descriptors);

        if (descriptors.Count > 0)
        {
            handSubsystem = descriptors[0].Create();   // Create the XRHandSubsystem instance
            handSubsystem.Start();                     // Must manually start subsystem
        }
        // -------------------------------------------------------------------

        localSpeed = 70f;
    }

    // ---------------------------------------------------------------
    //void Update()
    //{
    //    if (handSubsystem == null)
    //        return;

    //    var left = handSubsystem.leftHand;
    //    var right = handSubsystem.rightHand;

    //    ProcessHand(right, true);
    //    ProcessHand(left, false);
    //}

    // ---------------------------------------------------------------
    void ProcessHand(XRHand hand, bool isRight)
    {
        if (!hand.isTracked) return;

        // Joints
        var wrist = GetJointPose(hand, XRHandJointID.Wrist);
        var indexTip = GetJointPose(hand, XRHandJointID.IndexTip);
        var indexKnuckle = GetJointPose(hand, XRHandJointID.IndexMetacarpal);
        var middleTip = GetJointPose(hand, XRHandJointID.MiddleTip);
        var thumbTip = GetJointPose(hand, XRHandJointID.ThumbTip);
        var pinkyTip = GetJointPose(hand, XRHandJointID.LittleTip);

        float pinchStrength = ComputePinchStrength(thumbTip, indexTip);
        float avgTipToWrist = AverageDistanceToWrist(wrist, indexTip, middleTip, thumbTip, pinkyTip);

        bool isFist = avgTipToWrist < fistThreshold;
        bool indexExtended = IsIndexExtended(indexTip, indexKnuckle, middleTip);

        // PALM NORMAL (for palm up/down)
        Vector3 palmNormal = Vector3.zero;
        if (indexTip.HasValue && pinkyTip.HasValue && wrist.HasValue)
        {
            palmNormal = Vector3.Cross(
                indexTip.Value.position - wrist.Value.position,
                pinkyTip.Value.position - wrist.Value.position
            ).normalized;
        }

        // ------------------ EMERGENCY STOP ------------------
        if (isFist)
        {
            rover?.Stop();
            return;
        }

        // ------------------ DOUBLE PINCH TOGGLE ------------------
        if (pinchStrength > pinchThreshold)
        {
            HandlePinchToggle(isRight);
        }

        // ------------------ RIGHT-HAND PINCH = FORWARD + STEER ------------------
        if (isRight && pinchStrength > pinchThreshold)
        {
            if (wrist.HasValue && xrCamera != null)
            {
                Vector3 wristCam = xrCamera.transform.InverseTransformPoint(wrist.Value.position);

                if (Mathf.Abs(wristCam.x) > steerSensitivity)
                {
                    if (wristCam.x > 0) rover?.Right();
                    else rover?.Left();
                }
            }

            rover?.Forward();
            return;
        }

        // ------------------ LEFT-HAND PINCH = BACKWARD ------------------
        if (!isRight && pinchStrength > pinchThreshold)
        {
            rover?.Backward();
            return;
        }

        // ------------------ INDEX POINTING = DIRECTION DRIVE ------------------
        if (indexExtended)
        {
            if (indexTip.HasValue && indexKnuckle.HasValue)
            {
                Vector3 dir = (indexTip.Value.position - indexKnuckle.Value.position).normalized;
                Vector3 flat = Vector3.ProjectOnPlane(dir, Vector3.up);

                float forward = Vector3.Dot(flat, xrCamera.transform.forward);
                float lateral = Vector3.Dot(flat, xrCamera.transform.right);

                if (forward > 0.3f) rover?.Forward();
                else if (forward < -0.3f) rover?.Backward();

                if (lateral > 0.3f) rover?.Right();
                else if (lateral < -0.3f) rover?.Left();
            }

            return;
        }

        // ------------------ PALM UP / DOWN = SPEED CHANGE ------------------
        if (palmNormal != Vector3.zero)
        {
            float dotUp = Vector3.Dot(palmNormal, Vector3.up);

            if (Time.time - lastPalmActionTime > palmActionCooldown)
            {
                if (dotUp > palmUpDotThreshold)
                {
                    localSpeed = Mathf.Clamp(localSpeed + speedStepPalm * Time.deltaTime, 0f, 100f);
                    rover?.OnSpeedChanged(localSpeed);
                    lastPalmActionTime = Time.time;
                }
                else if (dotUp < palmDownDotThreshold)
                {
                    localSpeed = Mathf.Clamp(localSpeed - speedStepPalm * Time.deltaTime, 0f, 100f);
                    rover?.OnSpeedChanged(localSpeed);
                    lastPalmActionTime = Time.time;
                }
            }
        }

        // ------------------ WRIST ROLL = AR / VR TOGGLE ------------------
        if (wrist.HasValue && indexTip.HasValue && xrCamera != null)
        {
            Vector3 handRight = xrCamera.transform.InverseTransformPoint(indexTip.Value.position)
                               - xrCamera.transform.InverseTransformPoint(wrist.Value.position);

            float roll = Vector3.SignedAngle(Vector3.forward, handRight, Vector3.up);

            if (Mathf.Abs(roll) > 80f)
            {
                if (roll > 0) passthrough?.SetAR();
                else passthrough?.SetVR();
            }
        }
    }

    // ---------------------------------------------------------------
    Pose? GetJointPose(XRHand hand, XRHandJointID id)
    {
        XRHandJoint joint = hand.GetJoint(id);

        if (joint.TryGetPose(out Pose pose))
            return pose;

        return null;
    }

    float ComputePinchStrength(Pose? thumb, Pose? index)
    {
        if (!thumb.HasValue || !index.HasValue) return 0f;

        float d = Vector3.Distance(thumb.Value.position, index.Value.position);
        return Mathf.Clamp01(1f - (d * 10f));
    }

    float AverageDistanceToWrist(Pose? wrist, params Pose?[] tips)
    {
        if (!wrist.HasValue) return 999f;

        float sum = 0;
        int count = 0;

        foreach (var t in tips)
        {
            if (t.HasValue)
            {
                sum += Vector3.Distance(wrist.Value.position, t.Value.position);
                count++;
            }
        }

        return count == 0 ? 999f : sum / count;
    }

    bool IsIndexExtended(Pose? tip, Pose? knuckle, Pose? middleTip)
    {
        if (!tip.HasValue || !knuckle.HasValue) return false;

        float d = Vector3.Distance(tip.Value.position, knuckle.Value.position);
        float midD = middleTip.HasValue ? Vector3.Distance(middleTip.Value.position, knuckle.Value.position) : 0f;

        return (d > pointExtendThreshold) && (d > midD * 0.9f);
    }

    void HandlePinchToggle(bool isRightHand)
    {
        if (!isRightHand) return;

        float t = Time.time;

        if (t - lastDoublePinchTime <= doublePinchWindow)
        {
            roverEnabled = !roverEnabled;
            if (!roverEnabled) rover?.Stop();
            lastDoublePinchTime = -10f;
        }
        else
        {
            lastDoublePinchTime = t;
        }
    }
}
