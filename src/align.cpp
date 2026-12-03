#include <opencv2/opencv.hpp>

#include "align.h"
#include "helpers.h"
#include "frameInfo.h"

// /**
//  * @brief Get the center of mass object
//  *
//  * @param mask single channel 8-bit binary bit mask of pixels on disc
//  * @return cv::Point, center of mass of planet
//  */

// cv::Point get_center_of_mass(const cv::Mat mask)
// {

//     cv::Moments m = cv::moments(mask, true);

//     if (std::abs(m.m00) < 1e-8)
//     {
//         throw std::runtime_error("Zero-area blob");
//     }

//     double x = m.m10 / m.m00;
//     double y = m.m01 / m.m00;

//     cv::Point p(x, y);
//     return p;
// }

/**
 * @brief aligns frame by centroid
 *
 *  aligns frame so that its planet center of mass matches with that of the reference frame
 *
 * @param frame ,atrox object with 8-bit single channel matrix
 * @param cm cv::Point center of mass of frame to align
 * @param ref cv::Point center of mass of reference frame
 * @return cv::Mat aligned frame
 */
cv::Mat get_aligned_by_centroid(cv::Mat frame, cv::Point cm, cv::Point ref)
{

    cv::Mat aligned_frame;

    double offset_x, offset_y;
    offset_x = cm.x - ref.x;
    offset_y = cm.y - ref.y;
    cv::Mat translation_matrix = (cv::Mat_<double>(2, 3) << 1, 0, -1 * offset_x, 0, 1, -1 * offset_y);
    int height = frame.cols;
    int width = frame.rows;

    cv::warpAffine(frame, aligned_frame, translation_matrix, cv::Size(width, height));
    return aligned_frame;
}

/**
 * @brief sets member variables with reference frame information
 *
 * @param frame
 */

void Aligner::setRefFrame(frameInfo frame)
{
    ref_frame = frame;
    ref_cm = get_planet_center(frame.frame, frame.planet_mask);
};

/**
 * @brief aligns frame to center of mass of reference
 *
 * @param frame
 * @return frameInfo
 */

frameInfo Aligner::alignFrame(frameInfo frame)
{
    cv::Point cm = get_planet_center(frame.frame, frame.planet_mask);
    frameInfo aligned_frame;
    aligned_frame.frame = get_aligned_by_centroid(frame.frame, cm, ref_cm);
    return aligned_frame;
}

cv::Point2f get_planet_center(const cv::Mat &frame, const cv::Mat &mask)
{

    std::vector<std::vector<cv::Point>> contours;

    // gets outline of jupiter

    cv::findContours(
        mask,
        contours,
        cv::RETR_EXTERNAL,
        cv::CHAIN_APPROX_NONE);

    if (contours.empty())
        return cv::Point2f(-1, -1);

    // Find largest contour.
    auto largest = std::max_element(
        contours.begin(),
        contours.end(),
        [](const auto &a, const auto &b)
        {
            return cv::contourArea(a) < cv::contourArea(b);
        });

    cv::Point2f center;
    cv::RotatedRect ellipse = cv::fitEllipse(*largest);
    cv::Point2f ellipse_center = ellipse.center;
    return ellipse_center;

    // cv::minEnclosingCircle(*largest, center, radius);

    // cv::Mat debug;
    // cv::cvtColor(frame, debug, cv::COLOR_GRAY2BGR);

    // // Draw detected contour (green)
    // cv::drawContours(
    //     debug,
    //     std::vector<std::vector<cv::Point>>{*largest},
    //     0,
    //     cv::Scalar(0, 255, 0),
    //     1);

    // Draw enclosing circle (red)
    // cv::circle(
    //     debug,
    //     center,
    //     static_cast<int>(radius),
    //     cv::Scalar(255, 0, 0),
    //     2);

    // Draw center point (blue)
    // cv::drawMarker(
    //     debug,
    //     center,
    //     cv::Scalar(255, 0, 0),
    //     cv::MARKER_CROSS,
    //     15,
    //     2);

    // draw planet mask center (green)
    // cv::Point old_center = get_center_of_mass(mask);
    // cv::drawMarker(
    //     debug,
    //     old_center,
    //     cv::Scalar(0, 255, 0),
    //     cv::MARKER_CROSS,
    //     15,
    //     2);

    // draw ellipse center (red)

    // cv::drawMarker(
    //     debug,
    //     ellipse_center,
    //     cv::Scalar(0, 0, 255),
    //     cv::MARKER_CROSS,
    //     15,
    //     2);
    // cv::ellipse(debug, ellipse, cv::Scalar(0, 0, 255), 2);

    // cv::imshow("Planet Detection", debug);
    // cv::waitKey(0);

    // if (cm_type == "mask")
    // {
    //     return old_center;
    // }
    // else if (cm_type == "circle")
    // {
    //     return center;
    // }
    // else if (cm_type == "ellipse")
    // {
    //     return ellipse_center;
    // }

    // throw std::runtime_error("bad cm type");
}
